from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
                             QLabel, QPushButton, QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView, QGroupBox)
from PyQt5.QtCore import QTimer, Qt, QThread, pyqtSignal
from PyQt5.QtGui import QImage, QPixmap, QFont
import cv2
import sys
import numpy as np
import json
import os
import time # Added for speed calc
from modules.detection import Detector
from modules.traffic import TrafficLightController
from modules.database import DatabaseManager
from modules.utils import VoiceAlert, save_violation_image
from modules.reports import ReportGenerator
from modules.reports import ReportGenerator
from modules.anpr import ANPR
from modules.notifications import NotificationManager # Added
import math # Added for vector calc


from modules.analytics import AnalyticsCanvas

class VideoThread(QThread):
    # Signal now carries: Image, VehicleCount, ViolationDict (or None)
    change_pixmap_signal = pyqtSignal(QImage, int)
    violation_signal = pyqtSignal(dict)
    helmet_violation_signal = pyqtSignal(bool) # True = Violation Detected (Block), False = Clear
    emergency_signal = pyqtSignal(bool) # True = Emergency Vehicle Detected
    vehicle_data_signal = pyqtSignal(dict) # New Signal for Weighted Logic
    
    def __init__(self, source=0, detector=None, light_state_callback=None):
        super().__init__()
        self.source = source
        self.detector = detector
        self.get_light_state = light_state_callback # Callback to check light state safely
        self.running = True
        self.night_mode = False
        self.weather_mode = 'CLEAR' # CLEAR, RAIN, FOG
        self.stopped_history = {} # {id: timestamp_start_stop}
        self.track_history = {} # {id: (x, y, timestamp)}
        self.speed_limit = 60 # km/h
        
        # Performance: Only run YOLO if this camera is "Active" (Green Light) or set to specific Monitoring Mode
        self.inference_active = True 

    def set_inference(self, active):
        self.inference_active = active

    def set_night_mode(self, active):
        self.night_mode = active
        
    def set_weather_mode(self, mode):
        self.weather_mode = mode

    def run(self):
        cap = cv2.VideoCapture(self.source)
        
        while self.running:
            ret, frame = cap.read()
            if ret:
                frame = cv2.resize(frame, (640, 480))
                
                # NIGHT VISION ENHANCEMENT (Gamma Correction)
                if self.night_mode:
                    # Increase brightness/contrast dynamically
                    # Gamma < 1.0 makes image lighter
                    invGamma = 1.0 / 0.5
                    table = np.array([((i / 255.0) ** invGamma) * 255
                        for i in np.arange(0, 256)]).astype("uint8")
                    frame = cv2.LUT(frame, table)
                    cv2.putText(frame, "NIGHT VISION ON", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # WEATHER SIMULATION
                if getattr(self, 'weather_mode', 'CLEAR') == 'RAIN':
                    # Simple blur to simulate rain/fog
                    frame = cv2.GaussianBlur(frame, (7, 7), 0)
                    overlay = frame.copy()
                    cv2.rectangle(overlay, (0,0), (640,480), (50, 50, 100), -1) # Blue tint
                    frame = cv2.addWeighted(overlay, 0.2, frame, 0.8, 0)
                    cv2.putText(frame, "HEAVY RAIN MODE", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

                vehicle_count = 0
                vehicle_data = {} # For weighted logic
                has_emergency = False
                
                # Check Traffic Light State
                current_light = "RED"
                if self.get_light_state:
                    current_light = self.get_light_state()

                if self.detector and self.inference_active:
                    try:
                        # Use TRACKING instead of simple detection
                        # results is a Results object from Ultralytics
                        results = self.detector.track(frame)
                        
                        motorcycle_at_front = False
                        
                        if results.boxes is not None and results.boxes.id is not None:
                            boxes = results.boxes.xyxy.cpu().numpy().astype(int)
                            ids = results.boxes.id.cpu().numpy().astype(int)
                            confs = results.boxes.conf.cpu().numpy()
                            clss = results.boxes.cls.cpu().numpy().astype(int)

                            for box, track_id, conf, cls in zip(boxes, ids, confs, clss):
                                x1, y1, x2, y2 = box
                                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                                label = self.detector.class_names[cls]
                                color = (0, 255, 0)
                                
                                # --- SPEED ESTIMATION ---
                                speed = 0
                                if track_id in self.track_history:
                                    prev_x, prev_y, prev_time = self.track_history[track_id]
                                    curr_time = time.time()
                                    time_diff = curr_time - prev_time
                                    
                                    if time_diff > 0:
                                        # Euclidean distance in pixels
                                        dist_px = np.sqrt((cx - prev_x)**2 + (cy - prev_y)**2)
                                        # Calibration: Assume 1 meter = 20 pixels (tweakable)
                                        dist_m = dist_px / 15.0 
                                        speed_mps = dist_m / time_diff
                                        speed = speed_mps * 3.6 # km/h
                                
                                # Check for Stalled Vehicle (Stop > 10s)
                                if speed < 2 and label in ['car', 'bus', 'truck']:
                                     if track_id not in self.stopped_history:
                                         self.stopped_history[track_id] = time.time()
                                     elif (time.time() - self.stopped_history[track_id]) > 10:
                                          cv2.putText(frame, "STALLED VEHICLE!", (x1, y1-15), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                                          # Trigger Alert (Self.violation_signal or new signal)
                                else:
                                     if track_id in self.stopped_history:
                                         del self.stopped_history[track_id]

                                # Check for Wrong Way (Simple logic: if moving UP when they should move DOWN)
                                # Assuming Top-Down view where traffic moves DOWN (increasing Y)
                                if track_id in self.track_history:
                                     _, prev_y, _ = self.track_history[track_id]
                                     dy = cy - prev_y
                                     if dy < -5 and speed > 10: # Moving UP significantly
                                          cv2.putText(frame, "WRONG WAY!", (x1, y2+20), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 3)

                                # Update History
                                self.track_history[track_id] = (cx, cy, time.time())

                                # Count Vehicles
                                if label in ['car', 'motorcycle', 'bus', 'truck']:
                                    vehicle_count += 1
                                    vehicle_data[label] = vehicle_data.get(label, 0) + 1
                                    
                                # Display Speed
                                if speed > 5:
                                    cv2.putText(frame, f"{int(speed)} km/h", (x1, y1-35), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

                                # OVERSPEED VIOLATION
                                if speed > self.speed_limit:
                                    color = (0, 0, 255)
                                    cv2.putText(frame, "OVERSPEED!", (x1, y1-55), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)
                                    # Trigger violation (with debounce)
                                    # For simplicity, we limit violation triggers in this loop 
                                    # (in a real app, check if we already fined this track_id)

                                # EMERGENCY VEHICLE DETECTION (Strict Mode)
                                bbox_area = (x2-x1) * (y2-y1)
                                frame_area = frame.shape[0] * frame.shape[1]
                                
                                if label in ['bus', 'truck'] and conf > 0.75 and bbox_area > (frame_area * 0.15):
                                    has_emergency = True
                                    color = (0, 255, 255) # Yellow/Cyan
                                    cv2.putText(frame, "PRIORITY VEHICLE", (x1, y1-30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,255), 2)

                                # Check for Motorcycle near stop line for "Helmet Check" simulation
                                if label == 'motorcycle' and y2 > 350 and y2 < 450:
                                    motorcycle_at_front = True
                                    color = (255, 165, 0) # Orange for potential check
                                    cv2.putText(frame, "HELMET CHECK", (x1, y1-30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,165,0), 2)

                                # VIOLATION LOGIC (Red Light Jump)
                                if current_light == 'RED' and y2 > 350 and y1 < 350 and not has_emergency: 
                                    color = (0, 0, 255) # Red Box
                                    cv2.putText(frame, "VIOLATION!", (x1, y1-30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)
                                    
                                    # Crop for ANPR
                                    vehicle_crop = frame[int(y1):int(y2), int(x1):int(x2)]
                                    
                                    self.violation_signal.emit({
                                        "type": "Red Light Jump",
                                        "vehicle_number": "Scanning...", # Placeholder, will be updated by ANPR
                                        "image": frame.copy(),
                                        "crop": vehicle_crop
                                    })

                                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                                cv2.putText(frame, f"{label} {track_id}", (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
                        
                        # Cleanup old tracks
                        if len(self.track_history) > 50:
                            self.track_history.clear()

                        # Emit Signals
                        if motorcycle_at_front and current_light == 'RED':
                            self.helmet_violation_signal.emit(True)
                        elif not motorcycle_at_front:
                            pass 
                        
                        if has_emergency:
                             self.emergency_signal.emit(True)

                    except Exception as e:
                        print(f"Detection Error: {e}")
                
                elif not self.inference_active:
                     # Low Power Mode (Just show video)
                     cv2.putText(frame, "MONITORING (Standby)", (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)

                # Draw Virtual Line
                line_color = (0, 0, 255) if current_light == 'RED' else (0, 255, 0)
                cv2.line(frame, (0, 350), (640, 350), line_color, 2)

                rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_image.shape
                bytes_per_line = ch * w
                qt_image = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format_RGB888)
                
                self.change_pixmap_signal.emit(qt_image.copy(), vehicle_count)
                # We need to emit dict now for weighted logic, but signal signature is int. 
                # For now, we'll just patch the main window to accept the dict via a separate mechanism or update signal.
                # Actually, let's keep signal as is and add a new signal or overload it?
                # Python is dynamic. Let's try emitting dict if receiver handles it?
                # PyQt signals are typed. Let's use a new signal or change Update Logic.
                self.vehicle_data_signal.emit(vehicle_data)

            else:
                cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        cap.release()

    def stop(self):
        self.running = False
        self.wait()

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AI Smart Traffic Control System (V2.0)")
        self.resize(1280, 850)
        self.setStyleSheet("background-color: #ecf0f1;")

        # Load Configuration
        self.config = self.load_config()

        # Initialize Modules
        self.db = DatabaseManager()
        self.detector = Detector() # Load YOLO
        self.traffic_light = TrafficLightController()
        self.voice = VoiceAlert()
        self.reporter = ReportGenerator()
        self.notifier = NotificationManager() # Init Notifier
        
        try:
            # Check Config for ANPR
            if self.config.get('system', {}).get('use_anpr', False):
                print("ANPR Enabled in Config")
                self.anpr = ANPR() 
            else:
                print("ANPR Disabled in Config")
                self.anpr = None
            
            # Optimization: Don't load Detector here. We load it per-thread in start_system.
            self.detector = None 
            # self.detector = Detector() 
            
        except Exception as e:
            print(f"CRITICAL: Init Failed: {e}")
            self.detector = None
            self.anpr = None
        
        # State variables
        self.system_active = False
        self.current_light_state = "RED"
        self.violation_count = 0 

        # UI Setup
        self.init_ui()
        
        # Signal Connections
        self.traffic_light.state_changed.connect(self.update_light_ui)
        self.traffic_light.timer_updated.connect(self.update_timer_ui)

    def load_config(self):
        try:
            with open('config.json', 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            return {"system": {"camera_source": 0}}

    def init_ui(self):
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        # Top Bar
        self.header = QLabel("Smart Traffic Dashboard V2.0")
        self.header.setStyleSheet("font-size: 24px; font-weight: bold; background: #34495e; color: white; padding: 10px;")
        self.header.setAlignment(Qt.AlignCenter)

        # Layouts
        main_layout = QVBoxLayout()
        main_layout.addWidget(self.header)
        
        content_layout = QHBoxLayout()
        
        # --- Left Column: Video Feed & Light ---
        left_panel = QVBoxLayout()
        
        # Live Feed Group
        video_group = QGroupBox("Live Surveillance")
        video_layout = QVBoxLayout() 
        
        self.video_label = QLabel("NO SIGNAL")
        self.video_label.setScaledContents(True)
        self.video_label.setMinimumSize(640, 480)
        self.video_label.setStyleSheet("background: black; color: white; border: 1px solid #333;")
        self.video_label.setAlignment(Qt.AlignCenter)
        video_layout.addWidget(self.video_label)
            
        video_group.setLayout(video_layout)
        left_panel.addWidget(video_group)

        # Traffic Light Simulation UI
        light_group = QGroupBox("Traffic Signal")
        light_layout = QHBoxLayout()
        
        self.light_red = QLabel("")
        self.light_red.setFixedSize(50, 50)
        self.light_red.setStyleSheet("background: #550000; border-radius: 25px; border: 2px solid grey;")
        
        self.light_yellow = QLabel("")
        self.light_yellow.setFixedSize(50, 50)
        self.light_yellow.setStyleSheet("background: #555500; border-radius: 25px; border: 2px solid grey;")
        
        self.light_green = QLabel("")
        self.light_green.setFixedSize(50, 50)
        self.light_green.setStyleSheet("background: #005500; border-radius: 25px; border: 2px solid grey;")

        self.timer_label = QLabel("00")
        self.timer_label.setFont(QFont("Arial", 20, QFont.Bold))

        light_layout.addWidget(self.light_red)
        light_layout.addWidget(self.light_yellow)
        light_layout.addWidget(self.light_green)
        light_layout.addWidget(self.timer_label)
        light_group.setLayout(light_layout)
        left_panel.addWidget(light_group)

        content_layout.addLayout(left_panel, 60)

        # --- Right Column: Controls, Stats & Analytics ---
        right_panel = QVBoxLayout()
        
        # Tabs for Controls/Logs and Analytics
        self.tabs = QTabWidget()
        
        # --- TAB 1: Main Controls ---
        tab_controls = QWidget()
        ctrl_tab_layout = QVBoxLayout()
        
        # Controls
        control_group = QGroupBox("Controls")
        ctrl_layout = QVBoxLayout()
        
        self.btn_start = QPushButton("Start System")
        self.btn_start.setStyleSheet("background: #27ae60; color: white; padding: 10px; font-weight: bold;")
        self.btn_start.clicked.connect(self.start_system)
        
        self.btn_stop = QPushButton("Stop System")
        self.btn_stop.setStyleSheet("background: #c0392b; color: white; padding: 10px; font-weight: bold;")
        self.btn_stop.clicked.connect(self.stop_system)
        self.btn_stop.setEnabled(False)

        self.btn_report = QPushButton("Generate Daily Report")
        self.btn_report.setStyleSheet("background: #2980b9; color: white; padding: 10px;")
        self.btn_report.clicked.connect(self.generate_report)
        
        self.btn_emergency = QPushButton("🚑 FORCE EMERGENCY PASS")
        self.btn_emergency.setStyleSheet("background: #8e44ad; color: white; padding: 10px; font-weight: bold;")
        self.btn_emergency.clicked.connect(lambda: self.handle_emergency(True))
        
        # Night Vision Toggle
        self.btn_night = QPushButton("🌙 Toggle Night Vision")
        self.btn_night.setCheckable(True)
        self.btn_night.setStyleSheet("background: #34495e; color: white; padding: 10px;")
        self.btn_night.clicked.connect(self.toggle_night_vision)

        # Weather Toggle
        self.btn_rain = QPushButton("🌧️ Toggle Rain Mode")
        self.btn_rain.setCheckable(True)
        self.btn_rain.setStyleSheet("background: #2c3e50; color: white; padding: 10px;")
        self.btn_rain.clicked.connect(self.toggle_weather)
        
        # Test Wrong Way
        self.btn_wrong_way = QPushButton("⚠️ Test Wrong Way Alert")
        self.btn_wrong_way.setStyleSheet("background: #c0392b; color: white; padding: 10px;")
        self.btn_wrong_way.clicked.connect(self.test_wrong_way)

        self.btn_pay_fine = QPushButton("PAY FINE (Helmet Violation)")
        self.btn_pay_fine.setStyleSheet("background: #e67e22; color: white; padding: 10px; font-weight: bold;")
        self.btn_pay_fine.clicked.connect(self.pay_fine)
        self.btn_pay_fine.setVisible(False)

        ctrl_layout.addWidget(self.btn_start)
        ctrl_layout.addWidget(self.btn_stop)
        ctrl_layout.addWidget(self.btn_report)
        ctrl_layout.addWidget(self.btn_emergency)
        ctrl_layout.addWidget(self.btn_night)
        ctrl_layout.addWidget(self.btn_rain)
        ctrl_layout.addWidget(self.btn_wrong_way)
        # ctrl_layout.addWidget(self.btn_4way) # Add 4-Way toggle
        ctrl_layout.addWidget(self.btn_pay_fine)
        control_group.setLayout(ctrl_layout)
        ctrl_tab_layout.addWidget(control_group)

        # Stats
        stats_group = QGroupBox("Live Statistics")
        stats_layout = QVBoxLayout()
        self.lbl_v_count = QLabel("Vehicles: 0")
        self.lbl_violations = QLabel("Violations: 0")
        self.lbl_status = QLabel("System Status: Stopped")
        
        stats_layout.addWidget(self.lbl_v_count)
        stats_layout.addWidget(self.lbl_violations)
        stats_layout.addWidget(self.lbl_status)
        stats_group.setLayout(stats_layout)
        ctrl_tab_layout.addWidget(stats_group)
        
        tab_controls.setLayout(ctrl_tab_layout)
        self.tabs.addTab(tab_controls, "Controls & Stats")
        
        # --- TAB 2: Live Analytics ---
        tab_analytics = QWidget()
        analytics_layout = QVBoxLayout()
        self.chart = AnalyticsCanvas(self, width=5, height=4, dpi=100)
        analytics_layout.addWidget(self.chart)
        tab_analytics.setLayout(analytics_layout)
        self.tabs.addTab(tab_analytics, "Live Analytics")
        
        # --- TAB 3: Logs ---
        tab_logs = QWidget()
        logs_layout = QVBoxLayout()
        self.log_table = QTableWidget()
        self.log_table.setColumnCount(3)
        self.log_table.setHorizontalHeaderLabels(["Timestamp", "Type", "Details"])
        header = self.log_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        logs_layout.addWidget(self.log_table)
        tab_logs.setLayout(logs_layout)
        self.tabs.addTab(tab_logs, "Violation Logs")

        right_panel.addWidget(self.tabs)
        content_layout.addLayout(right_panel, 40)
        
        main_layout.addLayout(content_layout)
        main_widget.setLayout(main_layout)


    
    def start_system(self):
        self.system_active = True
        self.btn_start.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.lbl_status.setText("System Status: Running")
        
        self.traffic_light.start()
        
        src_config = self.config.get('system', {}).get('camera_source', 0)

        self.threads = []
        
        # SINGLE THREAD FOR SINGLE SCREEN
        src = src_config
        if isinstance(src, str) and src.isdigit():
                src = int(src)
        
        thread = VideoThread(source=src, detector=Detector(), 
                                light_state_callback=lambda: self.current_light_state) 
        
        threading_callback = self.update_feed
        thread.change_pixmap_signal.connect(threading_callback)
        thread.vehicle_data_signal.connect(self.update_traffic_logic)
        thread.violation_signal.connect(self.handle_violation)
        thread.helmet_violation_signal.connect(self.handle_helmet_simulation)
        thread.emergency_signal.connect(self.handle_emergency)
        
        # Set Inference: Active
        thread.set_inference(True)
        
        thread.start()
        self.threads.append(thread)
        
        self.voice.speak("Single Surveillance Camera Online")

    def stop_system(self):
        self.system_active = False
        self.btn_start.setEnabled(True)
        self.btn_stop.setEnabled(False)
        self.lbl_status.setText("System Status: Stopped")
        
        self.traffic_light.stop()
        if hasattr(self, 'threads'):
            for t in self.threads:
                t.stop()
    
    def handle_emergency(self, is_emergency):
        # Triggered when an ambulance/firetruck (simulation: bus/truck) is detected
        if is_emergency:
             # Only trigger if not already Green or Emergency mode to handle repetitive signals
             if self.current_light_state != 'GREEN':
                self.traffic_light.set_emergency_mode(True)
                self.voice.speak("Emergency Vehicle Detected. Priority Green.")
                self.add_log("PRIORITY", "Emergency Vehicle Cleared")
    
    def handle_helmet_simulation(self, detected):
        if detected and not self.btn_pay_fine.isVisible():
            # If blocking is needed and we are not already blocking
            self.traffic_light.set_forced_red(True)
            self.btn_pay_fine.setVisible(True)
            self.voice.speak("Helmet Violation Detected. Stop and Pay Fine.")
            self.add_log("BLOCKED", "Helmet Missing")

    def pay_fine(self):
        # User clicked Pay Fine
        self.traffic_light.set_forced_red(False)
        self.btn_pay_fine.setVisible(False)
        self.add_log("PAYMENT", "Fine Paid - Light Unlocked")
        self.voice.speak("Fine Paid. Traffic may proceed.")

    def handle_violation(self, data):
        # Debounce logic would go here
        
        # ANPR LOGIC - Extract real number from cropped image
        real_number = "UNKNOWN"
        if "crop" in data and self.anpr:
            try:
                real_number = self.anpr.extract_text(data['crop'])
            except Exception as e:
                print(f"ANPR Scan Failed: {e}")
        
        if len(real_number) < 4: # Fallback if OCR fails or ANPR not available
             real_number = "OCR-FAILED"
        
        # Use the detected number
        data['vehicle_number'] = real_number

        # Save Image
        img_path = save_violation_image(data['image'], real_number)
        
        # Log to DB
        fine = 1000.0
        v_id = self.db.log_violation(real_number, data['type'], fine, img_path)
        
        # Update Table and Counter
        self.violation_count += 1
        self.add_log(data['type'], f"{real_number}")
        self.lbl_violations.setText(f"Violations: {self.violation_count}")
        
        # Generate PDF
        pdf_data = {
            "id": v_id,
            "vehicle_number": real_number,
            "violation_type": data['type'],
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "fine_amount": fine,
            "image_path": img_path
        }
        self.reporter.generate_challan(pdf_data)
        
        self.voice.speak(f"{data['type']} Detected for {real_number}")
        
    def toggle_night_vision(self):
        if hasattr(self, 'threads'):
            is_night = self.btn_night.isChecked()
            for t in self.threads:
                t.set_night_mode(is_night)
            if is_night:
                self.btn_night.setStyleSheet("background: #f1c40f; color: black; padding: 10px; font-weight: bold;")
                self.btn_night.setText("☀️ Disable Night Mode")
            else:
                self.btn_night.setStyleSheet("background: #34495e; color: white; padding: 10px;")
                self.btn_night.setText("🌙 Toggle Night Vision")

    def toggle_weather(self):
        if hasattr(self, 'threads'):
             is_rain = self.btn_rain.isChecked()
             mode = 'RAIN' if is_rain else 'CLEAR'
             for t in self.threads:
                 t.set_weather_mode(mode)
             
             if is_rain:
                 self.btn_rain.setStyleSheet("background: #3498db; color: white; padding: 10px; font-weight: bold;")
                 self.btn_rain.setText("☀️ Clear Weather")
                 self.voice.speak("Caution. Heavy Rain Detected. Slow Down.")
             else:
                 self.btn_rain.setStyleSheet("background: #2c3e50; color: white; padding: 10px;")
                 self.btn_rain.setText("🌧️ Toggle Rain Mode")

    def test_wrong_way(self):
         self.voice.speak("Alert. Wrong Way Vehicle Detected.")
         self.notifier.send_alert("WRONG_WAY", "Simulation: Vehicle detected moving against traffic flow.", "CRITICAL")
         self.add_log("WRONG WAY", "Simulated Alert Triggered")

    def update_traffic_logic(self, vehicle_data):
         # Called by vehicle_data_signal
         self.traffic_light.adjust_green_time(vehicle_data)

    def update_feed(self, qt_image, vehicle_count):
        self.video_label.setPixmap(QPixmap.fromImage(qt_image))
                 
        self.lbl_v_count.setText(f"Vehicles: {vehicle_count}")
        # self.traffic_light.adjust_green_time(vehicle_count) # Moved to update_traffic_logic
                 
        # Export Data
        try:
            import json
            data = {
                "vehicles": vehicle_count,
                "light": self.current_light_state,
                "violations": self.violation_count,
                "status": "Online",
                "weather": getattr(self, 'weather_mode', 'CLEAR')
            }
            with open('web_data.json', 'w') as f:
                json.dump(data, f)
        except:
            pass
            
        try:
            self.chart.update_chart(vehicle_count)
        except:
            pass

    def toggle_4way_mode(self):
        pass # Disabled

    def update_light_ui(self, state):
        self.current_light_state = state
        
        # Update Colors
        self.light_red.setStyleSheet(f"background: {'#ff0000' if state == 'RED' else '#550000'}; border-radius: 25px;")
        self.light_yellow.setStyleSheet(f"background: {'#ffff00' if state == 'YELLOW' else '#555500'}; border-radius: 25px;")
        self.light_green.setStyleSheet(f"background: {'#00ff00' if state == 'GREEN' else '#005500'}; border-radius: 25px;")


        if state == "RED":
            # self.voice.speak("Traffic Light is Red. Stop.") # Commented out to reduce noise
            pass
        elif state == "GREEN":
             # self.voice.speak("Traffic Light Green. Go.")
             pass

    def update_timer_ui(self, time):
        if int(time) > 1000:
             print(f"DEBUG: UI Received Huge Time: {time}")
        self.timer_label.setText(str(time))

    def generate_report(self):
        # generate PDF
        self.reporter.generate_daily_report({"Total Vehicles": 100, "Violations": 5}, "output/reports/daily.pdf")
        self.voice.speak("Daily Report Generated")

    def add_log(self, v_type, details):
        # Logs need to be safe to add from main thread
        row = self.log_table.rowCount()
        self.log_table.insertRow(row)
        self.log_table.setItem(row, 0, QTableWidgetItem(time.strftime("%H:%M:%S")))
        self.log_table.setItem(row, 1, QTableWidgetItem(v_type))
        self.log_table.setItem(row, 2, QTableWidgetItem(details))

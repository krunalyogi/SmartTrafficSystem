import time
from PyQt5.QtCore import QObject, pyqtSignal, QTimer

class TrafficLightController(QObject):
    # Signals to update UI
    state_changed = pyqtSignal(str) # 'RED', 'YELLOW', 'GREEN'
    timer_updated = pyqtSignal(int) # Remaining seconds

    def __init__(self, green_time=10, yellow_time=3, red_time=10):
        super().__init__()
        self.green_time = green_time
        self.yellow_time = yellow_time
        self.red_time = red_time
        
        self.current_state = 'RED'
        self.remaining_time = self.red_time
        self.is_running = False
        self.forced_red = False # New flag to hold light on RED

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_state)

    def start(self):
        self.is_running = True
        self.current_state = 'RED'
        self.remaining_time = self.red_time
        
        # Emit initial state immediately so UI updates
        self.state_changed.emit(self.current_state)
        self.timer_updated.emit(self.remaining_time)
        
        self.timer.start(1000) # 1 second interval

    def stop(self):
        self.is_running = False
        self.timer.stop()
        
    def set_forced_red(self, active):
        """Enable or disable the forced red state (e.g., for violations)"""
        self.forced_red = active
        if active and self.current_state != 'RED':
            # Immediately switch to RED if forced
            self.current_state = 'RED'
            self.remaining_time = self.red_time
            self.state_changed.emit(self.current_state)

    def update_state(self):
        # If forced red is active, we just stay on RED forever (or until paid)
        if self.forced_red:
             # Ensure we are on RED
            if self.current_state != 'RED':
                self.current_state = 'RED'
                self.state_changed.emit(self.current_state)
            
            # Keep timer at 99 or similar to show it's waiting
            self.remaining_time = 99
            self.timer_updated.emit(self.remaining_time)
            return

        # Safety Check for Corruption
        if self.remaining_time > 200 or self.remaining_time < -5:
            self.remaining_time = 10
            
        self.remaining_time -= 1
        self.timer_updated.emit(self.remaining_time)

        if self.remaining_time <= 0:
            self.switch_light()

    def switch_light(self):
        if hasattr(self, 'is_4way') and self.is_4way:
            self.switch_light_4way()
            return

        if self.current_state == 'RED':
            if self.forced_red:
                 # Should be caught by update_state, but double check
                 self.remaining_time = self.red_time
                 return 
            self.current_state = 'GREEN'
            # Safety Check: Use bounded green_time
            if not isinstance(self.green_time, int) or self.green_time > 120 or self.green_time < 5:
                  print(f"CRITICAL: Invalid green_time {self.green_time}, resetting to 30.")
                  self.green_time = 30
            self.remaining_time = self.green_time
        elif self.current_state == 'GREEN':
            self.current_state = 'YELLOW'
            self.remaining_time = self.yellow_time
        elif self.current_state == 'YELLOW':
            self.current_state = 'RED'
            self.remaining_time = self.red_time
        
        self.state_changed.emit(self.current_state)

    def adjust_green_time(self, vehicle_data):
        """
        Dynamically adjust green time based on weighted traffic density.
        Args:
            vehicle_data: dict with counts {'car': 5, 'bus': 1, 'motorcycle': 3, ...}
        """
        # Weighted Scoring
        weights = {
            'car': 1,
            'bus': 2.5, # Buses need more time
            'truck': 2.0,
            'motorcycle': 0.8,
            'bicycle': 0.5
        }
        
        total_score = 0
        total_vehicles = 0
        
        if isinstance(vehicle_data, int): # Legacy support
             total_score = vehicle_data
             total_vehicles = vehicle_data
        else:
            for v_type, count in vehicle_data.items():
                total_score += count * weights.get(v_type, 1)
                total_vehicles += count

        # Smart Logic:
        # Base Green: 10s
        # Add 1.5s per score point
        # If score > 20 (Heavy Traffic), Add Bonus Flush Time (+15s)
        
        new_time = 10 + (total_score * 1.5)
        
        if total_score > 20: 
             new_time += 15 # Flush Queue
        
        # Limit Green Time: Min 10, Max 90
        val = max(10, min(new_time, 90))
        self.green_time = int(val)
        print(f"DEBUG: Adaptive Green Time set to {self.green_time} (Score: {total_score})")

    def set_emergency_mode(self, active):
        """Force GREEN light for Emergency Vehicles"""
        if active:
            self.current_state = 'GREEN'
            self.remaining_time = 20 # Give 20s clear window
            self.state_changed.emit(self.current_state)
            self.timer_updated.emit(self.remaining_time)
        # If inactive, we just let the timer run out naturally

    # --- 4-WAY INTERSECTION LOGIC ---
    def set_4way_mode(self, active):
        print(f"DEBUG: Toggling 4-Way Mode: {active}")
        self.is_4way = active
        self.current_lane = 1 # 1, 2, 3, 4
    
    def switch_light_4way(self):
        # Round Robin Logic: Lane 1 -> Lane 2 -> Lane 3 -> Lane 4 -> Lane 1
        # Implementation: We just emit "LANE X GREEN" signals?
        # For simplicity in this demo, we keep the main state as the "Active Lane's State"
        # and we rotate the "Active Lane" index.
        
        if self.current_state == 'RED':
             # Switch current lane to GREEN
             self.current_state = 'GREEN'
             # Safety Check
             if not isinstance(self.green_time, int) or self.green_time > 120 or self.green_time < 5:
                  self.green_time = 30
             self.remaining_time = self.green_time
        elif self.current_state == 'GREEN':
             self.current_state = 'YELLOW'
             self.remaining_time = self.yellow_time
        elif self.current_state == 'YELLOW':
             self.current_state = 'RED'
             self.remaining_time = self.red_time
             # Move to next lane
             self.current_lane += 1
             if self.current_lane > 4:
                 self.current_lane = 1
        
        # Emit complex state signal? For now, we reuse state_changed but maybe add lane info?
        # Let's emit a formatted string: "LANE_1_GREEN"
        self.state_changed.emit(f"LANE_{self.current_lane}_{self.current_state}")



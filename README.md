# AI Smart Traffic Control System

A complete, production-level Traffic Control System using Python, OpenCV, YOLOv8, and PyQt5. This system simulates a smart traffic environment, detecting vehicles, helmets, and violations (Speed, Red Light) without physical hardware.

## Features
- **Vehicle Detection & Counting**: Detects cars, bikes, buses using YOLOv8.
- **Traffic Light Simulation**: Fully functional GUI traffic light with logic.
- **Violation Detection**:
    - **Red Light Check**: Detects vehicles crossing a line during Red signal.
    - **Helmet Detection**: Checks for helmet on riders.
    - **Overspeed**: Estimates speed between frames.
- **ANPR (Number Plate Recognition)**: Extracts text from plates using EasyOCR.
- **Reporting**:
    - Generates PDF Challans for violations.
    - Daily PDF Summary Reports.
    - Excel/Database logging.
- **Voice Alerts**: TTS feedback for violations/signal changes.
- **Dashboard**: Modern PyQt5 UI with live feed, graphs, and controls.

## Folder Structure
```
SmartTrafficSystem/
│── models/              # YOLO weights (yolov8n.pt will auto-download here)
│── modules/             # Logic Modules (Detection, DB, Traffic)
│── dashboard/           # GUI Files (Login, Main Window)
│── output/              # Generated Reports & Charts
│   ├── challans/
│   └── reports/
│── config.json          # Settings
│── requirements.txt
│── run.py               # Main Entry Point
```

## Installation

1. **Install Python 3.9+**
2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
   *Note: PyTorch will be installed by ultralytics. For GPU support, check PyTorch website.*

3. **Install Tesseract (Optional)** if using Tesseract instead of EasyOCR, but this project defaults to EasyOCR.

## Usage

1. **Run the System**:
   ```bash
   python run.py
   ```
2. **Login**:
   - **Username**: `admin`
   - **Password**: `password123`
   *(Change these in `config.json`)*

3. **Dashboard Controls**:
   - Click **Start System** to begin video processing and light simulation.
   - The system will use your Webcam (Source 0) by default. To use a video file, edit `config.json` and change `"camera_source"` to the file path (e.g., `"traffic_video.mp4"`).

## Configuration (`config.json`)
- `camera_source`: `0` for webcam, or path to MP4 file.
- `thresholds`: Adjust speed limits and confidence thresholds.
- `credentials`: Update admin login.

## key Modules
- **`dashboard/main_window.py`**: The heart of the GUI and integration loop.
- **`modules/detection.py`**: YoloV8 wrapper.
- **`modules/traffic.py`**: Traffic light state machine.

## Mobile Camera Setup
You can use your smartphone as an IP Camera:
1.  **Android**: Install **IP Webcam** app from Play Store.
    - Open app, scroll to bottom, click **Start Server**.
    - Note the IP address (e.g., `http://192.168.1.5:8080`).
    - The video stream URL is usually `http://<IP>:8080/video`.
2.  **Config**: Update `config.json`:
    ```json
    "camera_source": "http://192.168.1.5:8080/video"
    ```

## How to Test the System
Since this is a simulation, you need to create the right conditions to see the alerts.

### 1. Source Video
*   **Best Way**: Download a "City Traffic" video from YouTube (720p is fine).
*   Look for overhead angles where cars are moving towards the camera.
*   Set the video path in `config.json` (`"camera_source": "C:/path/to/video.mp4"`).

### 2. Testing Red Light Violation
*   The system has a virtual "Stop Line" around the middle of the screen (Y=500 by default in config).
*   **Trigger**:
    1.  Wait for the System Traffic Light (on the left GUI) to turn **RED**.
    2.  If a vehicle crosses the virtual line (Y=500) while the light is RED, a violation is triggered.
    3.  You will hear a voice alert: "Red light violation".

### 3. Testing Helmet Detection
*   The system looks for the class `motorcycle` and then checks for `person` without `helmet`.
*   Note: Reliable helmet detection requires a specific model. The default `yolov8n.pt` detects people/bikes but might not distinguish helmets perfectly without training a custom dataset.

### 4. Verify Reports
*   After a violation is detected:
    *   Check `output/challans/` for a generated PDF.
    *   Check `output/logs.xlsx` (if enabled) or the database.

- **YOLO Traceback**: If model download fails, manually download `yolov8n.pt` and place it in root or `models/`.
- **Camera Error**: Ensure webcam is not used by another app.
- **Slow FPS**: YOLO requires a decent CPU/GPU.
    - The system runs detection in a separate thread.
    - If still slow, try using `yolov8n.pt` (Nano model) which is fastest.
    - Decrease camera resolution in `run.py` (currently resized to 640x480).
    - Ensure you have PyTorch with CUDA support if you have an NVIDIA GPU.


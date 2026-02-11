from ultralytics import YOLO
import cv2
import math

import torch 

class Detector:
    def __init__(self, model_path='yolov8n.pt', conf=0.45):
        # Check for GPU
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"Loading YOLOv8 on {self.device}...")
        
        self.model = YOLO(model_path)
        self.conf = conf
        # Class names for standard YOLOv8 COCO
        self.class_names = self.model.names 

    def detect(self, frame):
        """
        Run inference on the frame.
        Returns list of detections: [x1, y1, x2, y2, conf, class_id]
        """
        results = self.model(frame, stream=True, verbose=False, conf=self.conf)
        detections = []
        for r in results:
            boxes = r.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0]
                x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
                conf = math.ceil((box.conf[0] * 100)) / 100
                cls = int(box.cls[0])
                detections.append([x1, y1, x2, y2, conf, cls])
        return detections

    def track(self, frame):
        """
        Use YOLO built-in tracking.
        """
        results = self.model.track(frame, persist=True, verbose=False, conf=self.conf)
        return results[0]

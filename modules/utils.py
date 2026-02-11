import pyttsx3
import cv2
import os
from datetime import datetime
import threading

class VoiceAlert:
    def __init__(self):
        self.engine = pyttsx3.init()
        self.engine.setProperty('rate', 150)
        self.lock = threading.Lock()

    def speak(self, text):
        """Speak text in a separate thread to avoid blocking main loop."""
        def _speak():
            with self.lock:
                try:
                    self.engine.say(text)
                    self.engine.runAndWait()
                except RuntimeError:
                    pass # Engine might be busy
        
        t = threading.Thread(target=_speak)
        t.start()

def save_violation_image(frame, vehicle_id, output_dir="output/violations"):
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    filename = f"violation_{vehicle_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    path = os.path.join(output_dir, filename)
    cv2.imwrite(path, frame)
    return path

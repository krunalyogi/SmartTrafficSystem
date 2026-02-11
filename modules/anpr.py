import easyocr
import cv2
import numpy as np
import torch

class ANPR:
    def __init__(self):
        # Initialize EasyOCR reader (English + common)
        # Check GPU availability to prevent crashes on CPU-only systems
        use_gpu = torch.cuda.is_available()
        print(f"Initializing ANPR (EasyOCR) - GPU: {use_gpu}")
        try:
            self.reader = easyocr.Reader(['en'], gpu=use_gpu)
        except Exception as e:
            print(f"Failed to initialize EasyOCR with GPU={use_gpu}. Retrying with GPU=False...")
            self.reader = easyocr.Reader(['en'], gpu=False)

    def extract_text(self, image_crop):
        """
        Extract text from a cropped image of a number plate.
        """
        try:
            # Preprocessing for better OCR
            gray = cv2.cvtColor(image_crop, cv2.COLOR_BGR2GRAY)
            # Simple thresholding or blurring can help
            # _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY)
            
            result = self.reader.readtext(gray)
            text = ""
            for (bbox, t, prob) in result:
                if prob > 0.3: # Confidence threshold
                    text += t + " "
            
            return text.strip().upper().replace(" ", "")
        except Exception as e:
            print(f"ANPR Error: {e}")
            return "UNKNOWN"

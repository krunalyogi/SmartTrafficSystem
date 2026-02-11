from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
import os

class ReportGenerator:
    def __init__(self, output_dir="output/challans"):
        self.output_dir = output_dir
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

    def generate_challan(self, violation_data):
        """
        violation_data: dict with keys:
        id, vehicle_number, violation_type, timestamp, fine_amount, image_path, location
        """
        file_name = f"Challan_{violation_data['vehicle_number']}_{violation_data['id']}.pdf"
        file_path = os.path.join(self.output_dir, file_name)

        c = canvas.Canvas(file_path, pagesize=letter)
        w, h = letter

        # Header
        c.setFont("Helvetica-Bold", 24)
        c.drawString(200, h - 50, "TRAFFIC VIOLATION CHALLAN")
        
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, h - 100, f"Challan ID: #AI-{violation_data['id']}")
        c.drawString(350, h - 100, f"Date: {violation_data['timestamp']}")

        # Details
        c.setFont("Helvetica", 12)
        y = h - 150
        c.drawString(50, y, f"Vehicle Number: {violation_data['vehicle_number']}")
        y -= 30
        c.drawString(50, y, f"Violation Type: {violation_data['violation_type']}")
        y -= 30
        c.drawString(50, y, f"Location: {violation_data.get('location', 'Main Junction')}")
        y -= 30
        c.setFont("Helvetica-Bold", 14)
        c.drawString(50, y, f"Fine Amount: ${violation_data['fine_amount']}")

        # Image
        if violation_data.get('image_path') and os.path.exists(violation_data['image_path']):
            try:
                img = ImageReader(violation_data['image_path'])
                # Draw image (preserve aspect ratio approx)
                c.drawImage(img, 50, y - 350, width=400, height=300)
            except Exception as e:
                c.drawString(50, y - 50, "(Image not available)")

        # Footer
        c.setFont("Helvetica-Oblique", 10)
        c.drawString(50, 50, "This is a computer generated document. No signature required.")
        c.drawString(50, 35, "Powered by AI Smart Traffic System")

        c.save()
        return file_path

    def generate_daily_report(self, stats, output_path):
        # Ensure directory exists
        folder = os.path.dirname(output_path)
        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        # Implementation for a summary report
        c = canvas.Canvas(output_path, pagesize=letter)
        w, h = letter
        c.setFont("Helvetica-Bold", 20)
        c.drawString(50, h - 50, "Daily Traffic Report")
        
        y = h - 100
        c.setFont("Helvetica", 12)
        for key, value in stats.items():
            c.drawString(50, y, f"{key}: {value}")
            y -= 20
            
        c.save()

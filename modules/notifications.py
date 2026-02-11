import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime

class NotificationManager:
    def __init__(self, log_file='output/notifications.log'):
        self.log_file = log_file
        self.email_enabled = False # Default off to avoid errors
        self.smtp_server = "smtp.gmail.com"
        self.smtp_port = 587
        self.sender_email = "admin@smarttraffic.com"
        self.sender_password = "password"
        
        # Ensure log dir exists
        os.makedirs(os.path.dirname(self.log_file), exist_ok=True)

    def send_alert(self, subject, message, priority="HIGH"):
        """
        Log alert and optionally send email.
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{priority}] {subject}: {message}\n"
        
        # 1. Log to File
        try:
            with open(self.log_file, "a") as f:
                f.write(log_entry)
            print(f"ALERT LOGGED: {subject}")
        except Exception as e:
            print(f"Log Error: {e}")

        # 2. Simulation of SMS/Email
        if priority == "CRITICAL" and self.email_enabled:
             self._send_real_email(subject, message)
        
    def _send_real_email(self, subject, body):
        try:
            msg = MIMEMultipart()
            msg['From'] = self.sender_email
            msg['To'] = "police_control@city.gov"
            msg['Subject'] = f"TRAFFIC ALERT: {subject}"
            msg.attach(MIMEText(body, 'plain'))
            
            # Using Mock Context for Demo
            print(f" >> EMAIL SIMULATION: Sent '{subject}' to Police Control.")
            
            # Real code would be:
            # server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            # server.starttls()
            # server.login(...)
            # server.sendmail(...)
            # server.quit()
        except Exception as e:
            print(f"Email Failed: {e}")

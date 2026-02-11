from PyQt5.QtWidgets import QDialog, QVBoxLayout, QLabel, QLineEdit, QPushButton, QMessageBox
from PyQt5.QtCore import Qt
import json

class LoginDialog(QDialog):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Admin Login - Smart Traffic System")
        self.setFixedSize(300, 200)
        self.setStyleSheet("background-color: #2c3e50; color: white;")
        
        layout = QVBoxLayout()

        self.lbl_title = QLabel("System Login")
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setStyleSheet("font-size: 18px; font-weight: bold; margin-bottom: 20px;")
        layout.addWidget(self.lbl_title)

        self.txt_user = QLineEdit()
        self.txt_user.setPlaceholderText("Username")
        self.txt_user.setStyleSheet("padding: 8px; border-radius: 4px; background: white; color: black;")
        layout.addWidget(self.txt_user)

        self.txt_pass = QLineEdit()
        self.txt_pass.setPlaceholderText("Password")
        self.txt_pass.setEchoMode(QLineEdit.Password)
        self.txt_pass.setStyleSheet("padding: 8px; border-radius: 4px; background: white; color: black;")
        layout.addWidget(self.txt_pass)

        self.btn_login = QPushButton("Login")
        self.btn_login.setStyleSheet("background-color: #27ae60; padding: 10px; border-radius: 4px; font-weight: bold;")
        self.btn_login.clicked.connect(self.check_login)
        layout.addWidget(self.btn_login)

        self.setLayout(layout)

    def check_login(self):
        # In a real app, read from encrypted config or db
        # Here we read from config.json
        try:
            with open('config.json', 'r') as f:
                config = json.load(f)
                creds = config.get('credentials', {})
                admin_user = creds.get('admin_username', 'admin')
                admin_pass = creds.get('admin_password', 'admin')
        except:
            admin_user = "admin"
            admin_pass = "admin"

        if self.txt_user.text() == admin_user and self.txt_pass.text() == admin_pass:
            self.accept()
        else:
            QMessageBox.warning(self, "Error", "Invalid Username or Password")

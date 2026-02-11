import sys
# Import detection (and thus torch) BEFORE PyQt5 to avoid DLL hell/WinError 1114
# This is a common fix for Torch+PyQt on Windows
from modules.detection import Detector 

from PyQt5.QtWidgets import QApplication
from dashboard.login import LoginDialog
from dashboard.main_window import MainWindow

def main():
    app = QApplication(sys.argv)
    
    # 1. Admin Login
    login = LoginDialog()
    if login.exec_() == LoginDialog.Accepted:
        # 2. Launch Main Window
        window = MainWindow()
        window.show()
        sys.exit(app.exec_())
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()

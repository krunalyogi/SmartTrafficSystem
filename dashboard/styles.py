
DARK_THEME = """
/* Main Window Background */
QMainWindow {
    background-color: #1e272e;
}

/* Labels */
QLabel {
    color: #ecf0f1;
    font-family: 'Segoe UI', sans-serif;
    font-size: 14px;
}

/* Headers */
QLabel#Header {
    background-color: #2c3e50;
    color: #3498db;
    font-size: 28px;
    font-weight: bold;
    padding: 15px;
    border-bottom: 2px solid #3498db;
}

/* Statistics Cards */
QGroupBox {
    background-color: #2f3640;
    color: #bdc3c7;
    border: 1px solid #353b48;
    border-radius: 8px;
    margin-top: 20px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top center;
    padding: 5px 10px;
    background-color: #2f3640;
    border-radius: 5px;
}

/* Stat Numbers */
QLabel#StatNumber {
    font-size: 24px;
    font-weight: bold;
    color: #f1c40f;
}

/* Buttons */
QPushButton {
    background-color: #34495e;
    color: white;
    border-radius: 5px;
    padding: 10px;
    font-size: 14px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #3b556e;
}
QPushButton:pressed {
    background-color: #2c3e50;
}

QPushButton#BtnStart {
    background-color: #27ae60;
}
QPushButton#BtnStart:hover {
    background-color: #2ecc71;
}

QPushButton#BtnStop {
    background-color: #c0392b;
}
QPushButton#BtnStop:hover {
    background-color: #e74c3c;
}

QPushButton#BtnReport {
    background-color: #2980b9;
}
QPushButton#BtnReport:hover {
    background-color: #3498db;
}

QPushButton#BtnPay {
    background-color: #d35400;
    font-size: 16px;
    border: 2px solid #e67e22;
}
QPushButton#BtnPay:hover {
    background-color: #e67e22;
}

/* Table Widget */
QTableWidget {
    background-color: #2f3640;
    color: #ecf0f1;
    gridline-color: #353b48;
    border: none;
    font-size: 12px;
}
QHeaderView::section {
    background-color: #2c3e50;
    color: white;
    padding: 4px;
    border: 1px solid #353b48;
    font-weight: bold;
}
"""

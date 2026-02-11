@echo off
echo Starting Smart Traffic Web Dashboard...
echo IMPORTANT: Use http://localhost:5000 (NOT HTTPS)
start http://localhost:5000
py -3.11 web_app.py
pause


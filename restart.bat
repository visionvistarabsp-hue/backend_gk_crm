@echo off
cd C:\Users\User\OneDrive\Desktop\gk_crm_apk\backend
echo Killing any existing Flask processes...
taskkill /f /im python.exe 2>nul
timeout /t 2 /nobreak >nul
echo Starting Flask backend...
python -c "
import sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.run(host='0.0.0.0', port=8000, debug=True)
"
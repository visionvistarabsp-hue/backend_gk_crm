@echo off
cd C:\Users\User\OneDrive\Desktop\gk_crm_apk\backend
set PYTHONPATH=.
echo Starting Flask backend...
python - <<'PYEOF'
import sys
sys.path.insert(0, '.')
from app import create_app
app = create_app()
app.run(host='0.0.0.0', port=8000, debug=True)
PYEOF
"""
Nexus App — One-click launcher
Run:  python start.py
Then open:  http://127.0.0.1:8000/app/index.html
"""
import subprocess, sys, os

backend = os.path.join(os.path.dirname(__file__), "backend")
subprocess.run(
    [sys.executable, "-m", "uvicorn", "main:app", "--reload", "--host", "127.0.0.1", "--port", "8000"],
    cwd=backend
)

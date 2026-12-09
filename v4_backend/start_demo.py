import getpass, os, subprocess, sys
from pathlib import Path
import uvicorn
root=Path(__file__).resolve().parent.parent
for role in ("ADMIN","HR","MD"):
    while True:
        password=getpass.getpass(role+" demo password (12+ characters): ")
        if len(password)>=12 and len(password)<=256:
            os.environ["ERP_DEMO_"+role+"_PASSWORD"]=password
            break
        print("Password must be 12–256 characters.")
env={k:v for k,v in os.environ.items() if not k.startswith("ERP_DEMO_")}
frontend=subprocess.Popen(["cmd.exe","/c","npm run dev -- --host 127.0.0.1 --port 5174 --strictPort"],cwd=root/"frontend",env=env,creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
try:
    uvicorn.run("main:app",host="127.0.0.1",port=8000)
finally:
    subprocess.run(["taskkill","/PID",str(frontend.pid),"/T","/F"],capture_output=True)

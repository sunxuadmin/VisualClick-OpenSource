"""Isolated Windows CI: install old -> signed HTTPS download -> overlay new."""
import base64
from datetime import datetime,timedelta,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

if sys.platform!="win32" or os.environ.get("GITHUB_ACTIONS")!="true":
    raise SystemExit("Only isolated Windows CI is authorized for this automatic installation test.")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding,PublicFormat
from visualclick.network import HttpsTransport
from visualclick.updates import Policy,Updater
from visualclick.platforms.windows import WindowsDesktop
from tools.local_service import local_service

root=Path.cwd()
old=root/"artifacts/VisualClick-OpenSource-0.0.9-windows-x64-setup.exe"
new=root/"artifacts/VisualClick-OpenSource-0.1.1-windows-x64-setup.exe"
report={"environment":"GitHub Actions Windows Server 2022 VM; not physical Windows 10/11","checks":[]}
with tempfile.TemporaryDirectory(prefix="visualclick-ci-") as temp:
    folder=Path(temp)
    destination=folder/"installed"
    env={**os.environ,"LOCALAPPDATA":str(folder/"profile")}
    config=Path(env["LOCALAPPDATA"])/"VisualClickOpenSource/acceptance-sentinel.json"
    config.parent.mkdir(parents=True)
    config.write_text('{"schema":1,"acceptance_sentinel":true}',encoding="utf-8")
    before=config.read_bytes()
    def install(path):
        subprocess.run([str(path),"/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART",f"/DIR={destination}"],env=env,check=True,timeout=120)
    install(old)
    assert (destination/"VERSION.txt").read_text()=="0.0.9"
    with local_service(folder) as (base,context,routes):
        binary=new.read_bytes()
        key=Ed25519PrivateKey.generate()
        policy=Policy(base+"/visualclick/manifest.json",base+"/visualclick",key.public_key().public_bytes(Encoding.Raw,PublicFormat.Raw))
        data=dict(schema=1,product="visualclick-opensource",channel="visualclick-opensource-win64",platform="windows-x64",version="0.1.1",url=base+"/visualclick/setup.exe",sha256=hashlib.sha256(binary).hexdigest(),size=len(binary),expires=(datetime.now(timezone.utc)+timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ"))
        payload=json.dumps(data).encode()
        routes["/visualclick/manifest.json"]=json.dumps(dict(payload=base64.b64encode(payload).decode(),signature=base64.b64encode(key.sign(payload)).decode())).encode()
        routes["/visualclick/setup.exe"]=binary
        updater=Updater(policy,HttpsTransport(context),current="0.0.9")
        raw=updater.check()
        stage=updater.stage(raw,folder/"downloads")
        # Silent switches exist only in this CI harness; shipped updater is interactive.
        install(stage)
    assert (destination/"VERSION.txt").read_text()=="0.1.1"
    assert config.read_bytes()==before
    report["checks"].append("0.0.9 -> 0.1.1 overlay, HTTPS / Ed25519 / SHA-256, config retained: passed")
    # Inspect installed entry point without reserving the app's own F8 hotkey.
    from visualclick.platforms.windows import U,WNDPROC,W,C
    process=subprocess.Popen([str(destination/"VisualClick.exe")],env=env)
    try:
        found=[]
        @WNDPROC
        def visit(hwnd,param):
            pid=W.DWORD();U.GetWindowThreadProcessId(hwnd,C.byref(pid))
            if pid.value==process.pid and U.IsWindowVisible(hwnd):
                n=U.GetWindowTextLengthW(hwnd);title=C.create_unicode_buffer(n+1);U.GetWindowTextW(hwnd,title,n+1)
                if "VisualClick 0.1.1" in title.value:found.append(True)
            return True
        until=time.monotonic()+20
        while time.monotonic()<until and not found:
            if process.poll() is not None:raise AssertionError("Installed app exited early")
            U.EnumWindows(visit,0);time.sleep(.1)
        assert found,"Installed GUI window not observed"
        report["checks"].append("Installed VisualClick.exe default GUI entry point launched: passed")
    finally:
        process.terminate();process.wait(timeout=10)
    uninstaller=destination/"unins000.exe"
    subprocess.run([str(uninstaller),"/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART"],env=env,check=True,timeout=120)
    assert config.read_bytes()==before
    report["checks"].append("Uninstall retains user configuration: passed")
report["installer_sha256"]=hashlib.sha256(new.read_bytes()).hexdigest()
(root/"artifacts/windows-install-smoke.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
print(json.dumps(report,indent=2))

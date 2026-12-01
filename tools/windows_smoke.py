"""CI-only harmless GUI acceptance. Never targets an existing user application."""
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import subprocess
import socket
import sys
import time
from types import SimpleNamespace

if sys.platform != "win32" or os.environ.get("GITHUB_ACTIONS") != "true":
    raise SystemExit("This automated desktop acceptance runs only in isolated Windows CI.")

from visualclick.platforms.windows import WindowsDesktop, U, api, Input
from visualclick.gui import App
import tkinter as tk
import numpy as np

api(U,"SetForegroundWindow",W.BOOL,W.HWND)
api(U,"ShowWindow",W.BOOL,W.HWND,C.c_int)
api(U,"SetWindowPos",W.BOOL,W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT)

def wait_until(predicate,timeout=15):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        root.update()
        if predicate():return
        time.sleep(.03)
    raise AssertionError("GUI acceptance timeout")


network_attempts=[]
original_connect=socket.socket.connect
def deny_network(sock,address):
    network_attempts.append(True)
    raise AssertionError("Unexpected network connection during offline GUI flow")
socket.socket.connect=deny_network

desktop=WindowsDesktop()
root=tk.Tk()
app=App(root,desktop)
root.update()
demo=subprocess.Popen([sys.executable,"-m","visualclick","--demo"])
report={"environment":"GitHub Actions Windows runner; not physical Windows acceptance","checks":[]}
try:
    wait_until(lambda:any(w.pid==demo.pid for w,title in desktop.windows()))
    target=next(w for w,title in desktop.windows() if w.pid==demo.pid)
    U.SetWindowPos(target.handle,None,40,40,680,440,0x4)
    app.refresh()
    index=next(i for i,(w,title) in enumerate(app.windows) if w.pid==demo.pid)
    app.choice.current(index)
    app.authorized.set(True)
    app.capture()  # same callback as GUI button
    U.ShowWindow(target.handle,9)
    assert U.SetForegroundWindow(target.handle)
    wait_until(lambda:not app.busy)
    assert app.frame is not None,app.status.get()
    pixels=app.frame.astype(int)
    mask=(np.abs(pixels-np.array([28,101,184]))<3).all(axis=2)
    ys,xs=np.where(mask)
    assert len(xs)>100,"Demo blue button not captured"
    # Template includes the complete blue button, not the changing counter.
    left,top,right,bottom=xs.min(),ys.min(),xs.max()+1,ys.max()+1
    app.set_mode("template")
    app.drag_start(SimpleNamespace(x=(left+1)*app.scale,y=(top+1)*app.scale))
    app.drag_end(SimpleNamespace(x=(right-1)*app.scale,y=(bottom-1)*app.scale))
    assert app.template is not None
    app.run("preview")
    assert U.SetForegroundWindow(target.handle)
    wait_until(lambda:not app.busy)
    assert "未点击" in app.status.get(),app.status.get()
    report["checks"].append("GUI capture / template selection / preview: passed")
    app.run("once")
    assert U.SetForegroundWindow(target.handle)
    wait_until(lambda:not app.busy)
    assert "执行一次" in app.status.get(),app.status.get()
    wait_until(lambda:any(w.pid==demo.pid and "计数 1" in title for w,title in desktop.windows()))
    report["checks"].append("GUI one click increased harmless demo count to 1: passed")
    app.run("poll")
    assert U.SetForegroundWindow(target.handle)
    time.sleep(3.3)
    # Restore our own GUI: foreground change must stop the polling session.
    root.deiconify();root.lift();root.update()
    wait_until(lambda:not app.busy)
    assert "停止" in app.status.get(),app.status.get()
    report["checks"].append("Foreground switch stops polling: passed")
    app.run("poll")
    assert U.SetForegroundWindow(target.handle)
    wait_until(lambda:app.status.get().startswith("轮询已点击"))
    assert app.busy and not app.operation.is_set()
    keys=(Input*2)()
    for key in keys:
        key.type=1
        key.ki.wVk=0x77
    keys[1].ki.dwFlags=2
    assert U.SendInput(2,keys,C.sizeof(Input))==2
    wait_until(lambda:not app.busy)
    assert "停止" in app.status.get(),app.status.get()
    report["checks"].append("Global F8 stops a running harmless polling session: passed")
    assert not network_attempts
    report["checks"].append("Offline GUI flow attempted no network connections: passed")
    print(json.dumps(report,ensure_ascii=False,indent=2))
    Path("artifacts").mkdir(exist_ok=True)
    Path("artifacts/windows-gui-smoke.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
except Exception as exc:
    report["failure"]=str(exc)
    report["status"]=app.status.get()
    report["demo_titles"]=[title for w,title in desktop.windows() if w.pid==demo.pid]
    if app.frame is not None:
        from PIL import Image
        Path("artifacts").mkdir(exist_ok=True)
        Image.fromarray(app.frame).save("artifacts/harmless-demo-diagnostic.png")
    Path("artifacts/windows-gui-smoke.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=True,indent=2))
    raise
finally:
    app.close()
    demo.terminate()
    demo.wait(timeout=5)
    socket.socket.connect=original_connect

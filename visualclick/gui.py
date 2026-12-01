import functools
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import queue
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import numpy as np
from PIL import Image, ImageTk
from . import __version__
from .core import Halt, Rect, Session
from .matching import match_template
from .platforms import create_desktop
from . import storage

MESSAGES = {
    "low_confidence":"置信度不足，已停止。请重新截取清晰模板。",
    "ambiguous":"存在多个或相近候选，已停止。请缩小授权范围。",
    "featureless_template":"模板缺少纹理，请框选带文字或图标的完整按钮。",
    "foreground_changed":"前台窗口已切换，已停止。",
    "window_changed":"窗口位置、大小、DPI 或身份已变，需重新捕获授权。",
    "scope_occluded":"授权区域被其他窗口遮挡，已停止。",
    "scope_crosses_monitors":"授权区域跨越屏幕，请把窗口放在单个屏幕后重新捕获。",
    "window_unavailable":"授权窗口已关闭、隐藏或最小化。",
    "stopped":"已停止。继续操作需要再次手动启动。",
    "emergency_hotkey_unavailable":"无法注册全局 F8 急停，点击功能未启用。",
    "platform_not_supported":"首版操作层仅面向 Windows x64。macOS 尚未实现；可使用无害演示窗口。",
    "invalid_task":"任务文件无效或模板不安全，未载入。",
    "invalid_template":"模板至少 8×8 像素，且必须完全位于授权范围内。",
}


class App:
    def __init__(self, root, desktop):
        self.root, self.desktop = root, desktop
        self.frame = self.template = self.scope = self.window = None
        self.loaded = None
        self.busy = False
        self.operation = None
        self.results = queue.Queue()
        self.scale = 1
        self.mode = "scope"
        self.drag = None
        self.selection_id = None
        self.windows = []
        root.title(f"VisualClick {__version__} · 本地视觉助手")
        root.geometry(f"{min(1140,max(900,root.winfo_screenwidth()-60))}x{min(850,max(640,root.winfo_screenheight()-80))}")
        root.minsize(880, 620)
        root.configure(bg="#eef2f7")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#eef2f7")
        style.configure("TLabel", background="#eef2f7", font=("Segoe UI", 10))
        style.configure("TButton", padding=(10,7), font=("Segoe UI",10))
        style.configure("Title.TLabel", font=("Segoe UI",22,"bold"), foreground="#132d49")
        shell = ttk.Frame(root, padding=20)
        shell.pack(fill="both", expand=True)
        ttk.Label(shell, text="VisualClick", style="Title.TLabel").pack(anchor="w")
        ttk.Label(shell, text="离线识别 · 明确授权 · F8 全局急停    |    默认仅预览，任何异常立即停止").pack(anchor="w", pady=(0,14))
        row = ttk.Frame(shell)
        row.pack(fill="x")
        self.choice = ttk.Combobox(row, state="readonly", width=75)
        self.choice.pack(side="left", fill="x", expand=True)
        self.choice.bind("<<ComboboxSelected>>", self.change_window)
        ttk.Button(row, text="刷新窗口", command=self.refresh).pack(side="left", padx=6)
        ttk.Button(row, text="无害测试窗口", command=self.demo).pack(side="left")
        self.authorized = tk.BooleanVar(value=False)
        ttk.Checkbutton(shell, text="我已获准操作所选窗口，并授权截取该窗口用于本地识别", variable=self.authorized).pack(anchor="w", pady=8)
        controls = ttk.Frame(shell)
        controls.pack(fill="x")
        for text, cmd in [("1  捕获窗口", self.capture), ("2  框选授权范围", lambda:self.set_mode("scope")), ("3  框选按钮模板", lambda:self.set_mode("template")), ("载入任务", self.load), ("保存任务", self.save)]:
            ttk.Button(controls, text=text, command=self.safe(cmd)).pack(side="left", padx=(0,6))
        self.canvas = tk.Canvas(shell, bg="#17283b", height=440, highlightthickness=0, cursor="crosshair")
        self.canvas.pack(fill="both", expand=True, pady=12)
        self.canvas.create_text(420,200,text="选择窗口 → 捕获 → 框选范围 → 框选模板",fill="#c3d5e8",font=("Segoe UI",16))
        self.canvas.bind("<ButtonPress-1>", self.drag_start)
        self.canvas.bind("<B1-Motion>", self.drag_move)
        self.canvas.bind("<ButtonRelease-1>", self.safe(self.drag_end))
        self.canvas.bind("<Configure>", lambda e: self.render() if self.frame is not None and not self.busy else None)
        settings = ttk.Frame(shell)
        settings.pack(fill="x")
        self.threshold = tk.StringVar(value="0.93")
        self.interval = tk.StringVar(value="2.0")
        ttk.Label(settings,text="最低置信度 ≥0.90").pack(side="left")
        ttk.Entry(settings,textvariable=self.threshold,width=7).pack(side="left",padx=6)
        ttk.Label(settings,text="轮询间隔 1–60 秒").pack(side="left",padx=(14,0))
        ttk.Entry(settings,textvariable=self.interval,width=7).pack(side="left",padx=6)
        ttk.Label(settings,text="运行时最小化到任务栏；请手动切回授权窗口").pack(side="right")
        actions = ttk.Frame(shell)
        actions.pack(fill="x",pady=10)
        for text, mode in [("测试识别（不点击）","preview"),("执行一次点击","once"),("启动限频轮询","poll")]:
            ttk.Button(actions,text=text,command=self.safe(lambda m=mode:self.run(m))).pack(side="left",padx=(0,8))
        ttk.Button(actions,text="停止 / F8",command=self.stop).pack(side="right")
        self.status = tk.StringVar(value="尚未授权。窗口和截图不会上传，重启不会自动运行。")
        ttk.Label(shell,textvariable=self.status,wraplength=1050,foreground="#174d83").pack(anchor="w",pady=(2,10))
        bottom = ttk.Frame(shell)
        bottom.pack(fill="x")
        ttk.Button(bottom,text="隐私与更新状态",command=self.about).pack(side="right")
        self.log = logging.getLogger("visualclick")
        self.log.setLevel(logging.INFO)
        folder = storage.data_dir()
        folder.mkdir(parents=True,exist_ok=True)
        handler = RotatingFileHandler(folder/"events.log",maxBytes=100_000,backupCount=2,encoding="utf-8")
        handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
        self.log.addHandler(handler)
        self.refresh()
        self.root.after(50,self.pump)
        self.root.protocol("WM_DELETE_WINDOW",self.close)

    def safe(self, fn):
        @functools.wraps(fn)
        def call(*args):
            try:
                return fn(*args)
            except Exception as exc:
                self.fail(exc)
        return call

    def fail(self, exc):
        code = str(exc) if isinstance(exc,Halt) else "operation_failed"
        self.log.info(code if code in MESSAGES else "operation_stopped")
        self.status.set(MESSAGES.get(code, "操作已停止。请检查窗口、选区与参数后重试。"))

    def refresh(self):
        if self.busy:
            return
        try:
            self.windows = self.desktop.windows()
            self.choice["values"] = [title for _,title in self.windows]
            self.choice.set("")
            self.change_window()
        except Exception as exc:
            self.fail(exc)

    def change_window(self, event=None):
        self.stop()
        self.authorized.set(False)
        self.frame = self.template = self.scope = self.window = self.loaded = None
        self.canvas.delete("all")
        self.status.set("请确认所选窗口的操作授权。")

    def demo(self):
        if getattr(sys,"frozen",False):
            args = [sys.executable,"--demo"]
        else:
            args = [sys.executable,"-m","visualclick","--demo"]
        subprocess.Popen(args)
        self.status.set("无害窗口已启动；刷新列表后选中它。")

    def selected(self):
        index = self.choice.current()
        if not self.authorized.get() or index < 0 or index >= len(self.windows):
            raise Halt("authorization_required")
        return self.windows[index][0]

    def capture(self):
        if self.busy:
            return
        window = self.selected()
        # Refresh geometry only for explicit capture, preserving selected identity.
        current = self.desktop.snapshot(window.handle)
        if (current.pid,current.started) != (window.pid,window.started):
            raise Halt("window_changed")
        self.window = current
        self.scope = Rect(0,0,current.client.w,current.client.h)
        self.template = None
        def work(cancel):
            self.desktop.begin_guard(current,self.scope,cancel)
            return self.desktop.capture(current,self.scope), None
        self.launch("capture",work)

    def set_mode(self, mode):
        if self.busy or self.frame is None:
            return
        self.mode = mode
        self.status.set("请在截图上拖动框选" + ("授权识别/点击范围。" if mode == "scope" else "完整按钮（必须在蓝色授权范围内）。"))

    def drag_start(self, event):
        if self.busy or self.frame is None:
            return
        self.drag = (event.x,event.y)
        if self.selection_id:
            self.canvas.delete(self.selection_id)
        self.selection_id = self.canvas.create_rectangle(event.x,event.y,event.x,event.y,outline="#ffc458",width=2)

    def drag_move(self,event):
        if self.drag and self.selection_id:
            self.canvas.coords(self.selection_id,*self.drag,event.x,event.y)

    def drag_end(self,event):
        if not self.drag or self.busy:
            return
        x0,y0 = self.drag
        self.drag = None
        x1,y1 = event.x,event.y
        left,top = int(min(x0,x1)/self.scale),int(min(y0,y1)/self.scale)
        right,bottom = int(max(x0,x1)/self.scale),int(max(y0,y1)/self.scale)
        r = Rect(left,top,right-left,bottom-top)
        if not Rect(0,0,self.frame.shape[1],self.frame.shape[0]).contains(r):
            raise Halt("invalid_coordinate")
        if self.mode == "scope":
            self.scope, self.template = r,None
            self.mode = "template"
            self.status.set("范围已选定。接着框选其中的完整按钮作为模板。")
        else:
            if not self.scope.contains(r):
                raise Halt("invalid_template")
            template = self.frame[r.y:r.y+r.h,r.x:r.x+r.w].copy()
            match_template(template,template)
            self.template = template
            self.status.set(f"模板已就绪（{r.w}×{r.h}）。先测试识别，再手动启动点击。")
        self.render()

    def render(self, match=None):
        if self.frame is None:
            return
        h,w = self.frame.shape[:2]
        self.scale = min(max(1,self.canvas.winfo_width())/w,max(1,self.canvas.winfo_height())/h,1)
        self.photo = ImageTk.PhotoImage(Image.fromarray(self.frame).resize((max(1,int(w*self.scale)),max(1,int(h*self.scale)))))
        self.canvas.delete("all")
        self.canvas.create_image(0,0,anchor="nw",image=self.photo)
        if self.scope:
            r = self.scope
            self.canvas.create_rectangle(r.x*self.scale,r.y*self.scale,(r.x+r.w)*self.scale,(r.y+r.h)*self.scale,outline="#57b4ff",width=3)
        if match:
            r = match.rect.translated(self.scope.x,self.scope.y)
            self.canvas.create_rectangle(r.x*self.scale,r.y*self.scale,(r.x+r.w)*self.scale,(r.y+r.h)*self.scale,outline="#54ef98",width=3)
            self.canvas.create_text(r.x*self.scale,max(10,r.y*self.scale-12),anchor="w",text=f"{match.confidence:.3f}",fill="#54ef98",font=("Segoe UI",12,"bold"))

    def run(self,mode):
        if self.busy:
            return
        if self.window is None or self.template is None or self.selected().handle != self.window.handle:
            raise Halt("invalid_template")
        threshold,interval = float(self.threshold.get()),float(self.interval.get())
        if not .90 <= threshold <= .999:
            raise Halt("invalid_threshold")
        session = Session(self.desktop,self.window,self.scope,self.template,
                          lambda f,t:match_template(f,t,threshold),interval=interval)
        def work(cancel):
            session.stop_event = cancel
            self.desktop.begin_guard(session.window,session.scope,cancel)
            if mode == "preview":
                return session.preview()
            session.arm()
            result = session.step()
            if mode == "once":
                return result
            count = 1
            self.results.put(("progress",count,None))
            while not cancel.wait(interval):
                result = session.step()
                count += 1
                self.results.put(("progress",count,None))
            raise Halt("stopped")
        self.launch(mode,work)

    def launch(self,mode,work):
        self.busy = True
        cancel = threading.Event()
        self.operation = cancel
        self.status.set("3 秒后开始。请切回授权窗口；F8 随时停止。")
        self.desktop.emergency.clear()
        self.root.iconify()
        def worker():
            try:
                # Countdown is cancellable, including global F8 before guard starts.
                for _ in range(30):
                    if cancel.wait(.1) or self.desktop.emergency.is_set():
                        raise Halt("stopped")
                result = work(cancel)
                if mode == "once":
                    # SendInput queues events; do not restore our window over
                    # the target before its input loop consumes the click.
                    cancel.wait(.20)
                self.results.put((mode,result,None))
            except Exception as exc:
                self.results.put((mode,None,exc))
            finally:
                self.desktop.end_guard()
        threading.Thread(target=worker,daemon=True).start()

    def pump(self):
        try:
            while True:
                mode,result,error = self.results.get_nowait()
                if mode == "progress":
                    self.status.set(f"轮询已点击 {result} 次；F8 停止。")
                    self.log.info("click_success")
                    continue
                self.busy = False
                self.operation = None
                self.root.deiconify()
                if error:
                    self.fail(error)
                    continue
                frame,match = result
                if mode == "capture":
                    self.frame = frame
                    if self.loaded:
                        scope,template,dpi,size,threshold,interval = self.loaded
                        self.loaded = None
                        if dpi != self.window.dpi or size != (frame.shape[1],frame.shape[0]):
                            self.fail(Halt("window_changed"))
                            self.render()
                            continue
                        self.scope,self.template = scope,template
                    self.mode = "scope" if self.template is None else "template"
                    self.status.set("截图已捕获。框选授权范围和按钮模板。" if self.template is None else "本地任务已匹配窗口尺寸；请先测试识别。")
                else:
                    self.frame[self.scope.y:self.scope.y+self.scope.h,self.scope.x:self.scope.x+self.scope.w] = frame
                    self.status.set(f"{'识别成功（未点击）' if mode == 'preview' else '已执行一次点击'}；置信度 {match.confidence:.3f}，次候选 {match.runner_up:.3f}。")
                    self.log.info("preview_success" if mode == "preview" else "click_success")
                self.render(match)
        except queue.Empty:
            pass
        self.root.after(50,self.pump)

    def stop(self):
        if self.operation:
            self.operation.set()
        self.status.set("已停止；重新运行须手动启动。") if hasattr(self,"status") else None

    def save(self):
        if self.busy or self.template is None:
            raise Halt("invalid_template")
        path = filedialog.asksaveasfilename(defaultextension=".vctask",filetypes=[("VisualClick 本地任务","*.vctask")],initialdir=storage.data_dir())
        if path:
            storage.save_task(path,self.scope,self.template,self.window.dpi,(self.frame.shape[1],self.frame.shape[0]),float(self.threshold.get()),float(self.interval.get()))
            self.status.set("已保存本地任务（含按钮图像，请勿提交 Git）。运行授权不会保存。")

    def load(self):
        if self.busy:
            return
        path = filedialog.askopenfilename(filetypes=[("VisualClick 本地任务","*.vctask")],initialdir=storage.data_dir())
        if path:
            loaded = storage.load_task(path)
            self.change_window()
            self.loaded = loaded
            self.threshold.set(str(loaded[4]))
            self.interval.set(str(loaded[5]))
            self.status.set("任务已载入但未授权；确认所选窗口后重新捕获。DPI/尺寸不一致将拒绝模板。")

    def about(self):
        messagebox.showinfo("隐私与更新状态", "此开源版不包含遥测、统计上传或设备标识。\n截图和模板只在本机。任务文件保存在您选的位置。\n日志只记固定结果码，不含标题/文字/坐标。\n\n自动升级关闭：尚未配置独立 HTTPS 发布源及签名公钥。\n\nF8 为全局急停；焦点、遮挡、窗口变化会停止。\n原生桌面输入存在最后检查与系统投递之间的极短竞态，首版仅供无害窗口验收。")

    def close(self):
        self.stop()
        self.desktop.close()
        self.root.destroy()


def run():
    try:
        desktop = create_desktop()
    except Halt as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("VisualClick",MESSAGES.get(str(exc),"无法初始化安全操作层。"))
        root.destroy()
        return 2
    root = tk.Tk()
    App(root,desktop)
    root.mainloop()
    return 0

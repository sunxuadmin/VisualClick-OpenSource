"""Harmless acceptance target. No file/network/business actions."""
import tkinter as tk
from tkinter import ttk


def run():
    root = tk.Tk()
    root.title("VisualClick 无害测试窗口")
    root.geometry("680x440")
    root.configure(background="#edf3f9")
    count = tk.IntVar(value=0)
    count.trace_add("write", lambda *args:root.title(f"VisualClick 无害测试窗口 · 计数 {count.get()}"))
    ttk.Label(root, text="VisualClick · 点击验收", font=("Segoe UI", 22)).pack(pady=25)
    ttk.Label(root, text="按钮仅增加内存计数；关闭窗口即清零。").pack()
    ttk.Label(root, textvariable=count, font=("Segoe UI", 32)).pack(pady=12)
    area = tk.Frame(root, bg="#edf3f9")
    area.pack(pady=10)
    def button():
        return tk.Button(area, text="✦ 测试点击 +1", font=("Segoe UI",18,"bold"), bg="#1c65b8", fg="white", activebackground="#1c65b8", activeforeground="white", padx=20, pady=14, command=lambda:count.set(count.get()+1))
    button().pack(side="left", padx=16)
    twin = button()
    duplicate = tk.BooleanVar()
    def toggle():
        twin.pack(side="left", padx=16) if duplicate.get() else twin.pack_forget()
    ttk.Checkbutton(root, text="显示相同按钮（应触发歧义停止）", variable=duplicate, command=toggle).pack(pady=10)
    ttk.Label(root, text="测试：Alt+Tab 切换窗口、移动窗口、缩放、遮挡、关闭窗口。\n轮询应停止；恢复后必须重新手动启动。", justify="center").pack(pady=10)
    root.mainloop()

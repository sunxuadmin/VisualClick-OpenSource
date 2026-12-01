# 技术选型与约束

核对日期：2026-12-01。本公开版不含遥测。

| 方案 | 上游与许可 | 首版评估 |
|---|---|---|
| OculiX | [仓库](https://github.com/oculix-org/Oculix)、MIT，JVM/OpenCV，另有 OCR、VNC 等组件 | 成熟视觉自动化 IDE，但组件、脚本运行时及远程操作范围超出本次需求；没有复制其代码。若未来采用，必须逐项核查打包模块，不能将顶层 MIT 等同所有传递组件。 |
| OpenCV + PyAutoGUI | OpenCV 4.5+ [Apache-2.0](https://opencv.org/license/)；PyAutoGUI [BSD-3-Clause](https://github.com/asweigart/pyautogui/blob/master/LICENSE.txt) | PyAutoGUI [官方文档](https://pyautogui.readthedocs.io/en/latest/)说明仅主显示器支持，不能满足首版多屏安全边界；不作为生产输入依赖。 |
| **OpenCV + 独立 Win32 层** | OpenCV 4.12、Python/Tk、Pillow、ctypes 系统 API | 采用。离线模板匹配，无 OCR/模型服务/JVM。Windows 输入边界可审计，macOS 后续实现同一接口。 |

`core.Session` 管理 preview/armed/stopped，启动必须由用户动作触发；停止后不可复用同一个授权会话。`matching` 使用相关匹配，拒绝低纹理、低分以及高分次候选。模板不会自动缩放猜测，DPI 变化后重新捕获。

Windows 层启用 PerMonitorV2，以 HWND/PID/进程创建时间/物理客户区/DPI 绑定授权。用户手动选择前台窗口；屏幕截取仅限授权客户区/子范围。任何位于目标上方并与范围相交的可见顶层窗口均视为遮挡，透明层也保守拒绝。授权范围须在单个实际显示器内；支持主/副屏与负坐标，不支持一次跨屏范围。

独立线程注册全局 F8 与前台切换 WinEvent，同时循环检查窗口状态。光标移动后再次截图匹配，按钮移动或悬停变化造成分数不足即停止；点击前再检查前台、身份、范围、遮挡、鼠标下窗口、按键和急停状态。使用真实光标与 `SendInput`，不使用后台消息点击、驱动注入、提权或焦点抢占。原生输入仍存在不可完全消除的检查/投递竞态；不声称绝对安全。

上游 Win32 依据：[SetWinEventHook](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-setwineventhook)、[MOUSEINPUT](https://learn.microsoft.com/en-us/windows/win32/api/winuser/ns-winuser-mouseinput)、[物理光标坐标](https://learn.microsoft.com/en-us/windows/win32/menurc/about-cursors)。

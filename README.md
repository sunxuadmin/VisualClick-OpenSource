# VisualClick OpenSource

[English](README.en.md) · **简体中文**

离线按钮识别与受控点击工具，基于 OpenCV 模板匹配、Tk 图形界面和 Windows 原生操作层。**没有遥测、统计上传、设备标识或遥测开关。** 原创代码采用 [MIT 许可证](LICENSE)，第三方组件保留各自许可。

当前版本：**0.1.1 候选版**。界面目前为中文，英文说明提供对应按钮名称。

| 平台 | 状态 |
|---|---|
| Windows 10 2004+ / Windows 11 x64 | 已实现；以本仓库最新绿色 CI 的报告为准。物理设备、多屏和 100/125/150% DPI 完整矩阵仍待验收。 |
| macOS（Apple Silicon / Intel） | **尚未实现操作层，也没有 Mac 安装包**；只保留后续适配接口。 |
| Linux / Windows ARM64 | 未支持，不提供安装包。 |

## 下载、安装与卸载

1. 打开本仓库的 [Windows Actions](https://github.com/sunxuadmin/VisualClick-OpenSource/actions/workflows/windows.yml)，选择成功（绿色）的运行。
2. 下载其 `VisualClick-OpenSource-0.1.1-windows-x64-candidate` 工件并解压。GitHub 下载 Actions 工件可能要求登录；工件保留 30 天。
3. 在 `artifacts` 目录找到安装包及相邻 `.sha256` 文件，用 PowerShell 核对：

   ```powershell
   Get-FileHash .\VisualClick-OpenSource-0.1.1-windows-x64-setup.exe -Algorithm SHA256
   Get-Content .\VisualClick-OpenSource-0.1.1-windows-x64-setup.exe.sha256
   ```

4. 两个哈希一致后，运行安装包，从开始菜单 **VisualClick OpenSource → VisualClick** 启动。

候选包没有生产 Authenticode 签名；哈希比对只能确认文件一致，不能替代发布者签名。请遵守 Windows 和组织的安全策略。安装不需要管理员权限，默认目录为 `%LOCALAPPDATA%\Programs\VisualClickOpenSource`，与其他版本分开。

后续手动运行同一开源版的安装包即可覆盖安装。任务和日志位于独立用户目录，不会因覆盖安装或卸载而删除。在 Windows“已安装的应用”中卸载 VisualClick OpenSource；需要删除任务时，请自行处理保存的 `.vctask` 文件。

## 第一次使用：先用无害测试窗口

1. 点击 **无害测试窗口**，随后点击 **刷新窗口**，选择 `VisualClick 无害测试窗口`。测试按钮只增加内存计数，不执行业务操作。
2. 勾选“我已获准操作所选窗口，并授权截取该窗口用于本地识别”。
3. 点击 **1 捕获窗口**。主界面会最小化到任务栏；在 **3 秒内**手动切回所选测试窗口，保持它可见、无遮挡。
4. 回到截图，点击 **2 框选授权范围**，拖动框出允许识别和点击的区域。范围必须完全位于单个显示器内；窗口可以位于任意显示器。为完成初始捕获，请先将整个窗口放到同一屏幕。
5. 点击 **3 框选按钮模板**，在授权范围内框出带文字或图标的完整按钮。模板至少 8×8 像素，纯色块会被拒绝。
6. 点击 **测试识别（不点击）**，再次切回测试窗口。返回界面后，绿色框显示候选位置，并显示置信度和次候选分数。此步骤不点击。
7. 识别位置正确后，选择 **执行一次点击** 或 **启动限频轮询**，在倒计时内切回授权窗口。单次点击应使测试计数增加 1。
8. **按 F8 全局急停**。也可切换前台窗口使任务停止，或回到主界面点击 **停止 / F8**。停止后不会自动恢复。

默认阈值为 **0.93**，允许范围 0.90–0.999；默认间隔 **2 秒**，允许范围 1–60 秒。置信度是图像匹配分数，不是正确点击的概率保证。不要通过盲目降低阈值解决歧义。

## 保存、载入与重新授权

- **保存任务**：将模板图像、授权范围、DPI、窗口尺寸、阈值和间隔存入你选定的 `.vctask` 文件。
- **载入任务**：先选窗口，再载入任务，重新勾选授权并捕获。DPI 或客户区尺寸不一致时会拒绝复用模板。
- 任务文件不保存窗口身份、运行状态或授权；重启、重新加载均不会自动点击。
- 窗口移动、缩放或切换 DPI 后，重新捕获并选取模板。

## 为什么会停止？

| 提示/现象 | 处理方法 |
|---|---|
| 低置信度、模板缺少纹理 | 重新框选清晰、完整、有文字或图标的按钮；检查主题和 DPI 是否变化。 |
| 多个候选或分数接近 | 缩小授权范围，确保只包含一个目标；不要强行点击。 |
| 窗口/前台变化、丢失窗口 | 恢复正确窗口，重新捕获并手动启动。 |
| 授权范围被遮挡 | 移开遮挡窗口、菜单或浮层，重新测试；透明浮层也可能被保守拒绝。 |
| 区域跨屏 | 将窗口移到一个显示器后重新捕获。 |
| F8 注册失败 | 关闭占用 F8 的程序后重新启动；急停不可用时不会启用操作层。 |
| 鼠标/修饰键正在按住 | 松开按键后重新启动，避免与人工输入混合。 |

每次点击都重新截图、匹配和校验窗口。光标移动后还会重新识别；悬停引起目标移动或匹配失败时停止。原生桌面输入仍存在最后检查与系统投递之间的极短竞态，不能提供绝对原子性保证。

## 隐私、网络和升级

- **此版本不带遥测**：没有采集器、上报地址、统计偏好、设备 ID 或上传接口。
- 截图保留在内存；保存的任务含按钮图像和范围，属于你的本地文件，请勿提交至仓库或公开 issue。
- `%LOCALAPPDATA%\VisualClickOpenSource\events.log` 仅保存固定结果码及本地时间，不记录窗口标题、文本或坐标。旧日志会滚动限制大小。
- **生产在线升级关闭**，应用没有自动联网检查或更新任务。源代码保留独立的 HTTPS、Ed25519 签名和 SHA-256 校验模块，隔离 CI 验证覆盖安装；这不代表生产升级已接通。见 [更新协议](docs/INTEGRATIONS.md)。
- 软件不提供后台隐身点击、验证码处理、凭据处理、安全保护绕过或第三方反自动化规避。

## 从源码运行与构建

Windows 安装 Python 3.12 **x64**（含 Tcl/Tk），然后：

```powershell
git clone https://github.com/sunxuadmin/VisualClick-OpenSource.git
cd VisualClick-OpenSource
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m visualclick
# 仅打开无害窗口：
.venv\Scripts\python -m visualclick --demo
```

构建安装包需在 Windows x64 安装官方 Inno Setup 6，并让虚拟环境的 Python 位于当前 PowerShell PATH：

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
.\packaging\build.ps1 -Version 0.1.1
```

输出位于 `artifacts`。构建自动收集第三方许可；发布时必须一并保留。依赖下载需要联网，识别和点击在本地离线运行。

## 验证与贡献

最新结果见 [Actions](https://github.com/sunxuadmin/VisualClick-OpenSource/actions) 及工件中的 `unit-tests.xml`、`windows-gui-smoke.json`、`windows-install-smoke.json`。仅绿色运行代表该提交通过对应检查。托管 Windows Server 2022 VM 不等同物理 Windows 10/11、多屏/DPI 实测，也不证明 macOS 可用。

详见 [验收范围](docs/VALIDATION.md)、[架构](docs/ARCHITECTURE.md)、[第三方许可](THIRD_PARTY_NOTICES.md)。提交问题时附软件版本、平台和固定错误码即可，**不要上传真实业务截图、任务文件、窗口标题或凭据**。

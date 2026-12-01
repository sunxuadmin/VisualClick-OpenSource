# VisualClick OpenSource

[简体中文](README.md) · **English**

An offline tool for matching visible buttons and performing guarded clicks, built with OpenCV, Tk and a native Windows adapter. **No telemetry, analytics uploads, device identifiers or telemetry switches.** Original code is licensed under [MIT](LICENSE); dependencies retain their own licenses.

Current version: **0.1.1 candidate**. The application UI is currently Chinese; the guide below maps the visible labels to English actions.

| Platform | Status |
|---|---|
| Windows 10 2004+ / Windows 11 x64 | Implemented. Check the latest successful CI evidence for this repository. Physical-device, multiple-monitor and 100/125/150% DPI acceptance is still outstanding. |
| macOS (Apple Silicon / Intel) | **No automation adapter or Mac installer yet.** A platform boundary is reserved for future implementation. |
| Linux / Windows ARM64 | Unsupported; no installer. |

## Download, install and uninstall

1. Open [Windows Actions](https://github.com/sunxuadmin/VisualClick-OpenSource/actions/workflows/windows.yml) and select a successful green run.
2. Download and extract its `VisualClick-OpenSource-0.1.1-windows-x64-candidate` artifact. GitHub may require sign-in to download Actions artifacts; retention is 30 days.
3. Find the installer and adjacent `.sha256` file in the `artifacts` subdirectory. Compare both hashes in PowerShell:

   ```powershell
   Get-FileHash .\VisualClick-OpenSource-0.1.1-windows-x64-setup.exe -Algorithm SHA256
   Get-Content .\VisualClick-OpenSource-0.1.1-windows-x64-setup.exe.sha256
   ```

4. If they match, run the installer. Launch **VisualClick OpenSource → VisualClick** from the Start menu.

This candidate has no production Authenticode signature. A matching hash confirms file consistency; it does not replace publisher authentication. Follow Windows and your organization's security policies. Installation needs no administrator rights and defaults to `%LOCALAPPDATA%\Programs\VisualClickOpenSource`, separately from other editions.

To install a newer open-source build manually, run its installer over the existing installation. Tasks and logs live outside the installation folder and are retained during upgrade and uninstall. Uninstall through Windows Installed Apps. Remove your saved `.vctask` files separately if desired.

## First run: use the harmless demo

1. Click **无害测试窗口** (harmless demo), then **刷新窗口** (refresh windows), and select `VisualClick 无害测试窗口`. The demo button only increments an in-memory counter.
2. Check the authorization statement beginning **我已获准操作所选窗口**. This authorizes local capture and operation of the selected window.
3. Click **1 捕获窗口** (capture window). The controller minimizes to the taskbar. Manually switch to the selected demo within **3 seconds**, keeping it visible and unobstructed.
4. In the captured image, choose **2 框选授权范围** (select authorized region), then drag a rectangle around the permitted search/click area. The region must fit within one monitor; the window may use any monitor. Keep the entire window on one monitor for the initial capture.
5. Choose **3 框选按钮模板** (select button template), then drag around a complete button containing text or an icon inside the authorized region. Templates must be at least 8×8 pixels; flat-color patches are rejected.
6. Click **测试识别（不点击）** (test recognition, no click) and switch back to the demo. The returned preview shows a green candidate box, confidence and runner-up score. No click occurs during this step.
7. Once the position is correct, choose **执行一次点击** (click once) or **启动限频轮询** (start rate-limited polling). Switch back to the authorized window during the countdown. One click should increase the demo counter by one.
8. Press **F8 to stop globally**. Switching foreground windows also stops the task; the controller has a **停止 / F8** stop button. A stopped task never resumes automatically.

The default threshold is **0.93**, adjustable from 0.90 to 0.999. The default interval is **2 seconds**, adjustable from 1 to 60 seconds. Confidence is an image-matching score, not a guaranteed probability of a correct click. Do not lower the threshold blindly to overcome ambiguity.

## Save, load and reauthorize

- **保存任务** (save task) writes the template image, region, DPI, client dimensions, threshold and interval to a `.vctask` file you choose.
- To use **载入任务** (load task), first select the window, load the task, check authorization again, then capture it. A DPI or client-size mismatch rejects reuse of the saved template.
- Tasks do not store window identity, running state or authorization. Restarting or loading never starts clicking.
- Recapture and select a fresh template after moving, resizing or changing the window's DPI.

## Why did it stop?

| Message / symptom | What to do |
|---|---|
| Low confidence or insufficient texture | Capture a clear, complete button with text/icon detail. Check theme and DPI changes. |
| Multiple or close candidates | Narrow the authorized region to one target. Do not force a click. |
| Foreground/window changed or window lost | Restore the intended window, recapture and start manually. |
| Region occluded | Move overlapping windows, menus or overlays away and test again. Transparent overlays may also be rejected conservatively. |
| Region crosses monitors | Move the window onto one monitor and recapture. |
| F8 registration failed | Close the application reserving F8 and restart. The adapter will not initialize without emergency stop. |
| Mouse button/modifier held | Release the input and restart to avoid mixing automation with manual input. |

Every click uses a fresh capture, match and window validation. Recognition is repeated after pointer movement; a moved target or failed hover-state match stops execution. Native desktop input still has a small unavoidable race between the last check and system delivery; it is not an atomic safety guarantee.

## Privacy, network and updates

- **This edition contains no telemetry:** no collector, reporting endpoint, analytics preference, device ID or upload interface.
- Screenshots stay in memory. Saved tasks include button imagery and region data; keep them local and out of Git and public issues.
- `%LOCALAPPDATA%\VisualClickOpenSource\events.log` stores fixed result codes and local timestamps only, without window titles, content or coordinates. Logs rotate with a size limit.
- **Production online updating is disabled.** The app does not automatically contact an update service. Source includes an isolated HTTPS / Ed25519 / SHA-256 update module and CI installation tests; this is not a connected production update service. See [update protocol](docs/INTEGRATIONS.md).
- No hidden background clicks, CAPTCHA handling, credential handling, security bypasses or evasion of third-party anti-automation measures.

## Run from source and build

Install official Python 3.12 **x64** with Tcl/Tk on Windows:

```powershell
git clone https://github.com/sunxuadmin/VisualClick-OpenSource.git
cd VisualClick-OpenSource
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m visualclick
# Open only the harmless demo:
.venv\Scripts\python -m visualclick --demo
```

To build an installer on Windows x64, install official Inno Setup 6 and put the virtual environment's Python on the current PowerShell PATH:

```powershell
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
.\packaging\build.ps1 -Version 0.1.1
```

Output appears in `artifacts`. The build collects dependency notices; retain them when distributing the application. Downloading dependencies requires network access; recognition and clicking operate locally offline.

## Validation and contributing

Consult [Actions](https://github.com/sunxuadmin/VisualClick-OpenSource/actions) and the artifact reports `unit-tests.xml`, `windows-gui-smoke.json`, and `windows-install-smoke.json`. Only a successful run establishes that its commit passed those checks. A hosted Windows Server 2022 VM is not physical Windows 10/11, multiple-monitor or DPI acceptance, and does not establish macOS support.

See [validation scope](docs/VALIDATION.md), [architecture](docs/ARCHITECTURE.md) and [third-party notices](THIRD_PARTY_NOTICES.md). When reporting a problem, provide the version, platform and fixed error code. **Do not upload real business screenshots, task files, window titles or credentials.**

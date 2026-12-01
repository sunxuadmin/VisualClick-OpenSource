# Validation scope / 验收范围

Use this repository's successful Actions run and uploaded reports as evidence for the exact commit. This checklist does not itself claim a pass.

## Automated checks / 自动检查

- Offline matching and fail-closed state policy: simulated monitor origins (including negative coordinates), 96/120/144 DPI, duplicate candidates, low scores, flat templates, identity/geometry/DPI changes, focus loss, occlusion during capture, emergency stop between matching and clicking, and target changes after pointer movement.
- Local task serialization: bounds validation and no restored window identity or running authorization.
- Signed updater: wrong key/signature, tampering, wrong product/channel/platform, downgrade, URL restrictions, size/expiry, TLS certificate trust, redirect refusal, user confirmation and rechecking a staged file before launch.
- Windows Server 2022 x64 CI: source GUI capture/template/preview, one harmless click increasing a counter, foreground loss and F8 stopping polling; native installer build; isolated HTTPS upgrade from 0.0.9 to 0.1.1; retained user data; installed GUI startup; uninstall retention.

Only `unit-tests.xml`, `windows-gui-smoke.json`, `windows-install-smoke.json` and a successful run establish the corresponding results. No telemetry service or collector is included.

## Still required on physical Windows 10/11 / 仍待实机验证

- Actual monitors to the left/right/above/below the primary display, including negative coordinates; 100/125/150% DPI with freshly captured templates. Cross-monitor regions must be rejected.
- Real pointer dragging and selection, preview, single click and rate-limited polling in the supplied harmless demo.
- F8 during countdown/matching/polling and refusal when another application reserves F8.
- Brief Alt+Tab away and back, overlays including transparent layers, movement/resizing, DPI changes, minimize/close, process restart and application restart. No automatic resume.
- Ordinary permissions and UIPI, screen lock, remote-session disconnect, sleep/resume and concurrent manual input.
- Physical installation, overlay upgrade and uninstall/reinstall; production signing and trust-chain validation when configured.

**No physical Windows acceptance is claimed. macOS automation is not implemented and no Mac installer is produced. / 未宣称 Windows 实机通过；macOS 操作层和安装包尚不存在。**

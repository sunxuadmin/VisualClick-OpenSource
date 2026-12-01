# Update protocol / 更新协议

**Production updating is disabled / 生产升级关闭。** `PRODUCTION_POLICY=None`. No production endpoint, signing private key or trusted public key is shipped. The GUI has no automatic update check. This edition has no telemetry implementation, preference or reporting interface.

Future activation requires a fixed, independently controlled HTTPS manifest URL, artifact base URL and Ed25519 public key, plus an explicit user-confirmation flow. Task files cannot supply trust anchors or endpoints. Do not enable unsigned automatic updates.

清单外层为 `payload`（base64 原始 JSON）和 `signature`（base64 Ed25519 签名）。先校验原始字节的签名，再解析；拒绝重复键。Payload 示例（占位哈希不能用于实际升级）：

```json
{"schema":1,"product":"visualclick-opensource","channel":"visualclick-opensource-win64","platform":"windows-x64","version":"0.1.2","url":"https://updates.example.test/visualclick/setup.exe","sha256":"64 lowercase hexadecimal characters","size":12345,"expires":"2026-12-20T00:00:00Z"}
```

Validation requires HTTPS certificate trust, no redirects, exact product/channel/platform, a strictly newer three-part version, an expiry within 31 days, an allowed artifact origin/path, size bounds, Ed25519 signature and artifact SHA-256. Checks repeat before launch; confirmation is mandatory. The normal launcher opens an interactive installer, without silent switches.

`tools/local_service.py` is a GET-only loopback HTTPS fixture. It creates a temporary test CA; signing keys are generated during tests and are never production credentials. Windows CI installs isolated version 0.0.9, downloads and verifies 0.1.1, installs it over the old version and checks retained user data and the installed GUI. Silent installation exists only in that isolated test harness. A passing test is not evidence of a live production update service.

签名清单中的哈希用于认证安装包内容。当前候选没有生产 Authenticode 证书；不得描述为已签名正式发布。真实 Windows 10/11 设备与生产发布流程仍需独立验收。

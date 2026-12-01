# VisualClick OpenSource contributor instructions

- This is a public, telemetry-free edition. Do not add analytics, reporting endpoints, device identifiers, or telemetry preferences.
- Operate only on a user-selected, explicitly authorized foreground window and region. Preview by default; stop on low confidence, ambiguity, focus/geometry/DPI changes, occlusion, invalid coordinates, or F8 emergency stop.
- Never add background clicks, credential handling, CAPTCHA solving, security bypasses, or anti-automation evasion.
- Screenshots, templates, user tasks, window titles, coordinates, credentials and local machine information must not enter Git or network payloads. Test-only images must be generated in isolated fixtures.
- Keep updates disabled until an independent trusted HTTPS source and signing public key are configured. Reject signature/hash failures and downgrades. Never publish unsigned automatic updates.
- Preserve the platform boundary. macOS automation is not implemented; Windows CI is not physical Windows 10/11 acceptance.
- Test changes before committing. Push only to this explicitly authorized public repository; never import private repository history or internal documents, and never force push.
- Ship both Chinese and English usage guides and third-party notices. Report the exact build commit, installer SHA-256, test evidence and remaining limitations.

<!-- lean-code-policy:start -->
## 精简实现与兜底边界

- 先找现有入口、调用方和可复用实现。用最小改动解决明确需求；不为假设中的未来需求加抽象层、配置项、依赖、通用框架或备用实现。
- 同一条业务规则只保留一个权威实现。修根因，不在调用链上重复校验、转换和兜底；未经验证，不删除现有兼容逻辑。
- 在外部输入与 I/O 边界校验。只捕获能处理的错误；不能恢复就明确失败，不返回假成功、空对象或假数据来掩盖错误。不默认无限重试；仅对明确可恢复的故障做有上限的重试，并防止副作用重复。
- 要新增兜底，先写清触发条件、明确收益和验证方式。不要为精简而删掉安全、权限、数据完整性、审计、必要兼容或恢复保护。
- 不顺手重构无关代码，不新增废弃分支、重复注释或仅转发的包装。改完用最小相关测试覆盖正常路径和真实失败路径；交付前复核是否重复、是否吞错、是否有不必要的代码。
<!-- lean-code-policy:end -->

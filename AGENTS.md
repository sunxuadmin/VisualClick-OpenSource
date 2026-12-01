# VisualClick OpenSource contributor instructions

- This is a public, telemetry-free edition. Do not add analytics, reporting endpoints, device identifiers, or telemetry preferences.
- Operate only on a user-selected, explicitly authorized foreground window and region. Preview by default; stop on low confidence, ambiguity, focus/geometry/DPI changes, occlusion, invalid coordinates, or F8 emergency stop.
- Never add background clicks, credential handling, CAPTCHA solving, security bypasses, or anti-automation evasion.
- Screenshots, templates, user tasks, window titles, coordinates, credentials and local machine information must not enter Git or network payloads. Test-only images must be generated in isolated fixtures.
- Keep updates disabled until an independent trusted HTTPS source and signing public key are configured. Reject signature/hash failures and downgrades. Never publish unsigned automatic updates.
- Preserve the platform boundary. macOS automation is not implemented; Windows CI is not physical Windows 10/11 acceptance.
- Test changes before committing. Push only to this explicitly authorized public repository; never import private repository history or internal documents, and never force push.
- Ship both Chinese and English usage guides and third-party notices. Report the exact build commit, installer SHA-256, test evidence and remaining limitations.

# Security Policy

## Supported versions

Only the latest release of Mawj receives security fixes. The in-app updater
(Guide & Updates → Check for Updates) always offers the newest version.

## Reporting a vulnerability

**Please do not open a public issue for security problems.**

Report privately through GitHub:
[Security → Report a vulnerability](https://github.com/es1515/Mawj/security/advisories/new).
Include the affected version, steps to reproduce and the impact you expect.
You will receive an acknowledgement within 7 days; confirmed issues are fixed in
a new release and credited in the advisory unless you prefer to stay anonymous.

## How Mawj protects users

- **Local by default:** audio analysis, Whisper transcription and video rendering
  run on the user's device. Online Google Speech is opt-in and asks for consent
  every time before any audio is uploaded.
- **Verified updates:** updates are fetched only over HTTPS from GitHub
  (`api.github.com`, `github.com`, `*.githubusercontent.com`), redirects to other
  hosts are refused, and an installer is executed only after its SHA-256 matches
  the checksum published with the release. Releases without a checksum are never
  auto-installed.
- **Verified AI models:** models come only from the official Hugging Face
  repositories at a pinned revision and are checked against Hugging Face's
  published SHA-256 / Git hashes before use.
- **Safe process handling:** FFmpeg is always started with an argument list
  (never a shell), so file names cannot inject commands.
- **Safe install / uninstall:** Mawj always installs into its own `Mawj` folder,
  needs no administrator rights, and the uninstaller only removes files it
  installed.
- **Supply chain:** dependencies are pinned for release builds
  (`constraints.txt`), audited with `pip-audit` in CI, scanned by CodeQL and
  kept current with Dependabot. Every release ships `SHA256SUMS.txt` and a
  signed build-provenance attestation:

  ```bash
  gh attestation verify Mawj_Setup_vX.Y.Z.exe --repo es1515/Mawj
  ```

- **No secrets:** the repository contains no API keys, tokens or credentials.

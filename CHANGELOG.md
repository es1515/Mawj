# Changelog

All notable changes to Mawj (مَوْج) are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.2.1] - 2026-12-09

### Changed
- New modern interface font: IBM Plex Sans Arabic, one matching family for Arabic and
  English across the app, the installer and the default subtitles (Cairo is still available).
- Waveforms use automatic gain per track: loud masters no longer pin every bar to the top,
  and quiet recordings move just as much. Default subtitles sit above the waveform.

### Fixed
- Karaoke subtitles showed Arabic words in reverse order.
- Bundled fonts failed to load when the install path contained non-ASCII (e.g. Arabic) characters.
- "&" disappeared from some buttons and section titles; the subtitle line editor had a duplicate title.
- GitHub now detects the project license as MIT; added the font licenses (OFL) next to the fonts.

## [1.2.0] - 2026-12-09

First public open-source release.

### Added
- Unified progress screen for every long operation (media loading, AI model download,
  transcription, video export, update download): current step, live percentage, MB / speed,
  frames rendered, elapsed time, time remaining and a working Cancel button.
- Whisper AI models download with byte-level progress, resume support and SHA-256 /
  Git-blob integrity verification, stored per user so transcription then works fully offline.
- Secure in-app updater: daily background check, "Update now / Later / Skip this version",
  HTTPS-only downloads from GitHub hosts, mandatory SHA-256 verification before anything runs,
  and seamless install-and-relaunch.
- FFmpeg is bundled with the app — users no longer need to install it.
- Installer `--silent`, `--update`, `--dir` and `--wait-pid` modes; registry entry shows version,
  publisher and size.
- `Mawj.exe --self-test` health check used by CI on every release build.
- Whisper automatically falls back to the CPU when an NVIDIA GPU is present but its CUDA
  libraries (cuBLAS/cuDNN) are missing, instead of failing the transcription.
- Automated release pipeline (GitHub Actions): tests, dependency audit, build, self-test,
  silent install test, SHA256SUMS.txt and signed build-provenance attestations.
- CI on every push / pull request, CodeQL security scanning and Dependabot updates.
- WebVTT subtitle import; per-user rotating log file.

### Changed
- One-folder application build: much faster start-up than the previous one-file exe.
- Version number now has a single source of truth (`mawj/__init__.py`).
- Copyright: Eslam Ali and Mawj Contributors (MIT License).

### Fixed
- Uninstaller could delete an entire user-chosen folder; Mawj now always installs into a
  dedicated `Mawj` folder and the uninstaller removes only the files it installed.
- Shortcuts and the Windows "Installed apps" entry are removed or updated only by the
  installation that created them, so a second (portable) copy can never break the main one.
- The app reported version 1.0.0 while the installer said 1.2.0, which would have shown a
  permanent "update available" message.
- The update checker treated "no releases / repository unreachable" as "up to date".
- Console windows flashed during FFmpeg operations in the packaged app.
- A Whisper failure silently uploaded audio to Google Speech; online recognition now only
  runs when chosen, after an explicit privacy confirmation.
- Temporary files were written to shared, predictable paths and never cleaned up.
- Audio loading froze the interface for long files.
- A cancelled or failed export left a broken partial video file behind.

[Unreleased]: https://github.com/es1515/Mawj/compare/v1.2.1...HEAD
[1.2.1]: https://github.com/es1515/Mawj/compare/v1.2.0...v1.2.1
[1.2.0]: https://github.com/es1515/Mawj/releases/tag/v1.2.0

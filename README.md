<div align="center">

<img src="mawj/assets/logo.png" width="112" alt="Mawj logo">

# Mawj (مَوْج)

**Audio Visualizer & AI Subtitles Studio for Windows**
**استوديو الموجات الصوتية والترجمة التلقائية بالذكاء الاصطناعي**

Created by **[Eslam Ali (إسلام علي)](https://github.com/es1515)** · with the Mawj Contributors

[![Latest release](https://img.shields.io/github/v/release/es1515/Mawj?sort=semver&color=00b4d8)](https://github.com/es1515/Mawj/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/es1515/Mawj/total?color=8b5cf6)](https://github.com/es1515/Mawj/releases)
[![CI](https://github.com/es1515/Mawj/actions/workflows/ci.yml/badge.svg)](https://github.com/es1515/Mawj/actions/workflows/ci.yml)
[![CodeQL](https://github.com/es1515/Mawj/actions/workflows/codeql.yml/badge.svg)](https://github.com/es1515/Mawj/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/github/license/es1515/Mawj?color=blue)](LICENSE)
[![Platform: Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D6)](#installation--التثبيت)

### [⬇️ Download for Windows · تحميل البرنامج](https://github.com/es1515/Mawj/releases/latest)

<img src="docs/images/studio-ar.png" alt="Mawj studio in Arabic: live waveform preview with Arabic subtitles" width="900">

</div>

---

## Overview / نظرة عامة

**Mawj** turns any song, podcast or video into a polished, shareable video: a
60 FPS animated audio visualizer, automatic Arabic or English subtitles generated
by a local Whisper AI model, and backgrounds from your own images or moving
videos, in every social-media aspect ratio.

**مَوْج** يحوّل أي ملف صوتي أو فيديو إلى مقطع احترافي جاهز للنشر: موجات صوتية
متحركة بمعدل 60 إطاراً في الثانية، وترجمة تلقائية للكلام العربي أو الإنجليزي
بنموذج Whisper يعمل محلياً على جهازك، مع خلفيات من صورك أو فيديوهاتك، وبكل
أبعاد منصات التواصل (تيك توك، ريلز، يوتيوب، إنستغرام).

## Try it in 2 minutes / جرّبه في دقيقتين

1. Download and run **`Mawj_Setup_v1.2.1.exe`** from [Releases](https://github.com/es1515/Mawj/releases/latest).
2. Click **Audio File** and pick any song, voice note or video.
3. Choose a waveform style, then drag it on the preview to place it.
4. *(Optional)* In **Subtitles**, press **Auto Transcribe**. The AI model downloads once with a
   progress screen, then everything runs offline on your PC.
5. In **Export**, pick a size (YouTube, TikTok/Reels, Instagram…) and press **Render Video (MP4)**.

١. حمّل **`Mawj_Setup_v1.2.1.exe`** من صفحة [الإصدارات](https://github.com/es1515/Mawj/releases/latest) وشغّله.
٢. اضغط **رفع ملف صوت** واختر أي أغنية أو تسجيل أو فيديو.
٣. اختر شكل الموجة واسحبها على المعاينة لمكانها.
٤. *(اختياري)* من **الترجمة والخطوط** اضغط **توليد تلقائي للكلام**.
٥. من **تصدير الفيديو** اختر المقاس واضغط **تصدير الفيديو النهائي (MP4)**.

<p align="center">
  <img src="docs/images/studio-en.png" alt="Mawj studio in English with the subtitles editor" width="900">
</p>

---

## Features / المميزات

### 🎵 7 visualizer engines · سبعة أشكال للموجات
Neon Bars · Rounded EQ · Smooth Fluid Wave · Radial Spectrum · Dual Horizon Mirror ·
Particle Cloud · Cyberpunk Laser. Drag the waveform directly on the live preview to
place it, or turn it off to export subtitles only. Automatic gain keeps the bars lively
for quiet recordings and loud masters alike.

<p align="center"><img src="docs/images/visualizers.png" alt="The 7 Mawj visualizer styles" width="760"></p>

### 🗣️ Local AI speech-to-text · تفريغ الكلام بالذكاء الاصطناعي محلياً
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) runs **on your device**:
  NVIDIA CUDA when available, otherwise optimized CPU int8.
- Silero voice-activity detection, an Arabic-aware prompt and word timestamps produce
  readable 4–7-word subtitle lines.
- Models: `Base` (~145 MB), `Small` (~460 MB, recommended for Arabic), `Medium` (~1.5 GB),
  `Large-v3 Turbo` (~1.6 GB). Each one downloads **once** with a progress screen and
  integrity check; after that transcription works offline.
- Optional online Google Speech engine. It asks for your consent before any audio is uploaded.
- Import / export **SRT** and **WebVTT**, and edit lines in the built-in table.

### 🎬 Backgrounds, typography & export · الخلفيات والخطوط والتصدير
- Image or **moving video** backgrounds (`.mp4 .mov .mkv .avi .webm`), composited with FFmpeg.
- Subtitle styles: Clean, Glass Box, Neon Glow, Karaoke (right-to-left aware for Arabic).
  Bundled modern [IBM Plex Sans Arabic](https://github.com/IBM/plex) and Cairo fonts plus all
  Windows fonts. Long lines wrap automatically.
- Aspect ratios: Auto (match media), 16:9, 9:16, 1:1, 4:5, 21:9 at 720p, 1080p or 4K, 30/60 FPS.

### ⏳ Progress you can see · شاشة تقدم لكل عملية
Every long operation (loading media, downloading an AI model, transcribing, rendering,
downloading an update) shows the current step, live percentage, MB and speed or frames
rendered, elapsed time and time remaining. Each one has a **Cancel** button, and a
cancelled export never leaves a broken file behind.

<p align="center"><img src="docs/images/progress.png" alt="Progress screens in English and Arabic" width="760"></p>

### 🔄 Secure automatic updates · تحديثات تلقائية آمنة
Mawj checks GitHub Releases once a day and offers *Update now / Later / Skip*. The
installer is downloaded over HTTPS from GitHub only and runs **only after its SHA-256
checksum is verified**. Mawj then updates in place and restarts. Details are in [SECURITY.md](SECURITY.md).

### 🌍 Bilingual · ثنائي اللغة
The whole interface is in Arabic (RTL) and English (LTR), and you can switch instantly.

---

## Installation / التثبيت

### Windows installer (recommended) · المثبّت الرسمي
1. Download **`Mawj_Setup_vX.Y.Z.exe`** from the [latest release](https://github.com/es1515/Mawj/releases/latest).
2. Run it and choose a location. Mawj always installs into its own `Mawj` folder and
   needs no administrator rights.
3. Launch Mawj from the Desktop or Start Menu. Future updates install from inside the app.

A portable zip (`Mawj_vX.Y.Z_portable_win64.zip`) is also attached to every release.

**Verify your download (optional):** compare the file's hash with `SHA256SUMS.txt`
from the release, or check its signed build provenance:

```powershell
Get-FileHash .\Mawj_Setup_vX.Y.Z.exe -Algorithm SHA256
gh attestation verify .\Mawj_Setup_vX.Y.Z.exe --repo es1515/Mawj
```

> Windows SmartScreen may warn about a new, unsigned app. Choose *More info → Run anyway*.

### Run from source · التشغيل من الكود المصدري
Requires Python 3.10+ (64-bit). FFmpeg is installed automatically via `imageio-ffmpeg`.

```bash
git clone https://github.com/es1515/Mawj.git
cd Mawj
python -m venv .venv
.\.venv\Scripts\Activate.ps1          # Windows PowerShell
pip install -r requirements.txt -c constraints.txt
python main.py
```

---

## Privacy / الخصوصية

- Audio analysis, Whisper transcription and video rendering run **entirely on your computer**.
- Mawj connects to the internet only to download an AI model you selected (once, from
  Hugging Face), to check for and download updates (GitHub), and to use Google Speech
  if you choose it and confirm.
- No telemetry, accounts or tracking. Logs stay local in `%LOCALAPPDATA%\Mawj\logs`.

---

## Development / التطوير

```bash
pip install -r requirements-dev.txt -c constraints.txt
python -m pytest -q                       # unit, integration & GUI tests
python -m pyflakes mawj main.py build_exe.py verify_pre_build.py tests installer scripts
python verify_pre_build.py                # end-to-end pre-build verification
python build_exe.py                       # -> dist/Mawj/Mawj.exe   (one-folder build)
python installer/build_installer.py       # -> dist/Mawj_Setup.exe
dist\Mawj\Mawj.exe --self-test            # headless health check of a build
```

Low on disk space? Set `MAWJ_BUILD_ROOT` (for example `$env:MAWJ_BUILD_ROOT = "F:\mawj-build"`) to write
the ~1 GB of build output to another drive.

Releases are fully automated: bump `mawj/__init__.py`, update `CHANGELOG.md`, push a
`vX.Y.Z` tag, and GitHub Actions builds, tests and publishes. See [CONTRIBUTING.md](CONTRIBUTING.md).

### Project structure

```text
Mawj/
├── main.py                    # Entry point (+ --version, --self-test)
├── build_exe.py               # PyInstaller one-folder build with version metadata
├── verify_pre_build.py        # End-to-end pre-build verification
├── requirements.txt           # Runtime dependencies
├── requirements-dev.txt       # Test / build / audit tools
├── constraints.txt            # Exact versions used for release builds
├── installer/
│   ├── install_core.py        # Safe install / upgrade / uninstall engine
│   ├── setup_wizard.py        # Branded bilingual setup wizard (GUI, --silent, --update)
│   ├── build_installer.py     # Builds dist/Mawj_Setup.exe
│   └── Mawj_Setup.iss         # Alternative Inno Setup script
├── mawj/
│   ├── __init__.py            # Version & authorship: single source of truth
│   ├── config.py              # Settings, presets, Arabic/English strings
│   ├── core/
│   │   ├── audio_processor.py # Media decoding, FFT spectrum
│   │   ├── subtitle_engine.py # Whisper / Google STT, SRT/VTT, subtitle rendering
│   │   ├── model_manager.py   # Verified Whisper model downloads
│   │   ├── video_engine.py    # Frame renderer streaming into FFmpeg
│   │   ├── video_player.py    # PyAV background video decoder
│   │   └── tasks.py           # Progress reporting & cancellation
│   ├── gui/                   # Main window, panels, progress screen, update UI, theme
│   ├── utils/                 # FFmpeg runner, secure downloader, updater, paths, logging
│   └── visualizers/           # 7 waveform renderers
├── scripts/check_release.py   # Release consistency checks
├── tests/                     # pytest suite
└── .github/                   # CI, release, CodeQL, Dependabot, issue templates
```

---

## Contributing / المساهمة

Bug reports, translations, ideas and pull requests are welcome. Please read
[CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md).
Report security issues privately as described in [SECURITY.md](SECURITY.md).

## License / الترخيص

**Mawj (مَوْج)** was created by **Eslam Ali (إسلام علي)**.
Copyright © 2026 Eslam Ali and [Mawj Contributors](AUTHORS.md). Released under the [MIT License](LICENSE).
If you reuse the code, keep the copyright notice. See [CITATION.cff](CITATION.cff) for how to cite the project.
Third-party components and their licenses are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

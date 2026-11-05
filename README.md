# Mawj (مَوْج)
**Ultra-Fast Audio Visualizer & AI Subtitles Studio for Desktop**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Developer: Eslam Ali](https://img.shields.io/badge/Developer-Eslam%20Ali-blueviolet.svg)](#)
[![Python: 3.10+](https://img.shields.io/badge/Python-3.10+-brightgreen.svg)](https://www.python.org/)
[![GUI: PyQt6](https://img.shields.io/badge/GUI-PyQt6-darkviolet.svg)](https://riverbankcomputing.com/software/pyqt/)
[![Speech-to-Text: Whisper AI](https://img.shields.io/badge/STT-Whisper%20AI%20Local-ff69b4.svg)](https://github.com/SYSTRAN/faster-whisper)
[![Render: 60 FPS Ultra](https://img.shields.io/badge/Render-60%20FPS%20Ultra-cyan.svg)](https://ffmpeg.org/)
[![Status: Production Ready](https://img.shields.io/badge/Status-Production%20Ready-success.svg)](#)

---

## Overview / نظرة عامة

**Mawj** is a cutting-edge desktop studio application built with Python and PyQt6 designed for content creators, musicians, podcasters, and video editors. It transforms any audio track or video into modern, high-definition 60 FPS audio visualizers with real-time waveform interaction, deep local Arabic speech recognition powered by Whisper AI, multiline word-wrapped subtitles, moving video overlays, and flexible aspect ratios.

**مَوْج** هو استوديو ديسكتوب عصري فائق السرعة والأداء مصمم لإنشاء موجات وأطياف صوتية احترافية متحركة بمعدل 60 إطاراً في الثانية. يتيح لك تحويل أي ملف صوتي أو فيديو إلى مقطع مرئي جذاب مع ترجمة تلقائية دقيقة للكلام مدعومة بمحرك الذكاء الاصطناعي المحلي (Whisper AI)، وكتابة الترجمة فوق الفيديوهات المتحركة، وتوافق كامل مع أبعاد منصات التواصل (تيك توك، ريلز، يوتيوب، وإنستغرام).

### Author & Developer / المطور وحقوق الملكية
- **Developer:** Eslam Ali (إسلام علي)
- **Copyright:** © 2026 Eslam Ali. Released under the open-source MIT License.

---

## Official Windows Setup Installer / مثبت البرنامج الرسمي

Mawj comes with an official standalone Windows Setup Wizard matching the application's dark glassmorphic brand identity:

- **Installer Executable:** `dist/Mawj_Setup.exe`
- **Features of the Setup Wizard:**
  - Modern frameless dark-glass interface with real-time bilingual support (العربية / English).
  - Installs to `%LOCALAPPDATA%\Programs\Mawj` (requires no administrative elevation).
  - Automatically creates **Desktop** and **Start Menu** shortcuts with multi-resolution brand icons.
  - Registers the application in Windows Installed Apps ("Programs and Features") with an automated uninstaller.
  - Option to launch Mawj immediately after setup finishes.
- **Inno Setup Script:** An alternative Inno Setup compiler script is also provided at `installer/Mawj_Setup.iss`.

---

## Key Features / المميزات الرئيسية

### 1. 7 Modern Waveform Spectrum Engines (محركات الموجات الصوتية السبعة)
- **Neon Bars (أعمدة نيون):** Glowing equalizers with dynamic frequency response.
- **Rounded EQ (أعمدة دائرية):** Sleek pill-shaped bars with soft rounded tops.
- **Smooth Fluid Wave (منحنى مائي انسيابي):** Continuous cubic bezier wave with liquid fluidity.
- **Radial Spectrum (طيف دائري نبضي):** 360-degree pulsating circular spectrum.
- **Dual Horizon Mirror (أفق مزدوج متطابق):** Mirrored symmetrical horizon audio peaks.
- **Particle Cloud (سحابة جزيئات صوتية):** Physics-inspired floating particle cloud reacting to beats.
- **Cyberpunk Laser (خطوط ليزر سايبورغ):** Futuristic grid lines with sharp digital reflections.
- **Waveform Toggle:** Option to easily enable or disable/hide the visualizer to export videos with only subtitles and background.

### 2. Deep Local Arabic AI Speech-to-Text (استخراج النص والكلام بالذكاء الاصطناعي المحلي)
- **Faster-Whisper Integration:** State-of-the-art OpenAI Whisper models running 100% locally on your machine with zero cloud dependence.
- **Zero Dropped Words:** Powered by built-in **Silero VAD** (Voice Activity Detection), speech is never chopped blindly across fixed time slices. Words are preserved completely in their natural sentence context.
- **Hardware Acceleration:** Automatic detection and utilization of NVIDIA CUDA GPU acceleration (`float16`) with seamless multi-threaded CPU fallback (`int8`).
- **Deep Arabic Comprehension:** Includes contextual initial prompt to guarantee correct Arabic orthography (همزات، تاء مربوطة، تشكيل) and colloquial dialect understanding.
- **Model Selection in UI:**
  - `Base`: Fast and lightweight (~145 MB).
  - `Small`: High accuracy, recommended for Arabic and dialects (~460 MB).
  - `Medium`: Professional-grade linguistic comprehension (~1.5 GB).
  - `Large-v3 Turbo`: State-of-the-art maximum accuracy (~1.6 GB).
- **Cloud Fallback:** Optional toggle to Google Cloud Speech recognition.
- **Word-Level Timestamps & Rhythm:** Automatically segments spoken sentences into rhythmic subtitle phrases (4 to 7 words) for optimal viewer readability.

### 3. Full Moving Video Background Overlay (الكتابة والرسم فوق فيديو متحرك)
- Supports using animated video backgrounds (`.mp4`, `.mov`, `.mkv`, `.avi`, `.webm`).
- Live video decoding during preview via `QVideoSink`.
- Transparent ARGB visualizer and subtitle overlay composited onto the original moving video stream using FFmpeg's `filter_complex overlay` pipeline.

### 4. Multiline Subtitle Word-Wrapping (نزول الكلام الطويل لسطر جديد تلقائياً)
- Subtitles automatically compute bounding width and wrap cleanly onto multiple centered lines within 85% of canvas width.
- Support for multiple subtitle styles:
  - Clean Minimalist
  - Glassmorphic Box (translucent dark container)
  - Neon Glow Outline
  - Karaoke Word Highlight

### 5. Flexible Dynamic Aspect Ratio (أبعاد مرنة تلقائية ومخصصة)
- **Auto (Match Image / Video):** Dynamically matches the resolution and aspect ratio of your uploaded background media without stretching.
- **Standard Presets:**
  - `16:9 Landscape` (YouTube, Desktop) - 1920x1080 / 4K / 720p
  - `9:16 Portrait` (TikTok, Reels, Shorts) - 1080x1920
  - `1:1 Square` (Instagram Feed) - 1080x1080
  - `4:5 Portrait` (Instagram Post) - 1080x1350
  - `21:9 Ultrawide` (Cinematic) - 2560x1080

### 6. Interactive Canvas & Modern Dark UI (تصميم تفاعلي وعصري)
- **Drag-and-Drop Placement:** Drag waveform or subtitles with your mouse directly in the live preview to position them anywhere.
- **Custom Frameless Title Bar:** Sleek title bar with embedded logo, version badge, breathing room for media status, and window controls.
- **Bilingual Support (العربية / English):** Instant language switching with dynamic RTL/LTR layout and default fonts (Cairo for Arabic, Segoe UI for English).
- **Built-in Guide & Update Checker:** Modal dialog detailing app capabilities, usage steps, and automated GitHub release checking.

---

## Project Structure / هيكلية المشروع

```text
Mawj/
├── main.py                  # Application entry point
├── build_exe.py             # PyInstaller core application packaging script
├── verify_pre_build.py      # End-to-end 21-point system verification suite
├── pytest.ini               # Pytest configuration
├── requirements.txt         # Production dependencies
├── LICENSE                  # MIT Open-Source License (attributing Eslam Ali)
├── README.md                # Comprehensive bilingual project documentation
├── installer/
│   ├── setup_wizard.py      # PyQt6 official Windows Setup Wizard
│   ├── build_installer.py   # Compiles setup wizard into dist/Mawj_Setup.exe
│   └── Mawj_Setup.iss       # Inno Setup compiler script
├── mawj/
│   ├── config.py            # Global settings, palettes, presets & translations
│   ├── assets/              # Logos, multi-res ICO, and typography (Cairo.ttf)
│   ├── core/
│   │   ├── audio_processor.py   # FFT spectrum & audio analysis engine
│   │   ├── subtitle_engine.py   # Whisper AI STT, VAD & subtitle renderer
│   │   ├── video_engine.py      # 60 FPS renderer & moving video overlay pipe
│   │   └── video_player.py      # Hardware-accelerated synchronized video decoder
│   ├── gui/
│   │   ├── main_window.py       # Main application window & workspace
│   │   ├── title_bar.py         # Custom frameless glass title bar
│   │   ├── canvas_view.py       # Interactive preview canvas
│   │   ├── controls_panel.py    # Media source & waveform customization
│   │   ├── subtitle_panel.py    # Typography, Whisper models & subtitle editor
│   │   ├── export_panel.py      # Video resolution, presets & export manager
│   │   ├── about_dialog.py      # Guide & developer credits modal dialog
│   │   ├── custom_widgets.py    # Non-native modern styled dropdowns
│   │   └── theme.py             # Dynamic glassmorphic dark stylesheet (QSS)
│   ├── utils/
│   │   ├── asset_helper.py      # Cross-platform asset locator
│   │   ├── font_loader.py       # Windows font discovery & Cairo registration
│   │   ├── logo_generator.py    # Programmatic icon & asset generation
│   │   └── updater.py           # GitHub Releases background update checker
│   └── visualizers/             # 7 Modular waveform renderers
└── tests/                   # Automated unit & integration tests (19 tests)
```

---

## Installation & Usage / التثبيت والاستخدام

### Method 1: Using the Official Windows Setup Installer (Recommended)
1. Download `Mawj_Setup.exe` from the latest release or build it locally.
2. Run `Mawj_Setup.exe`.
3. Choose your desired install location and shortcuts preferences.
4. Launch Mawj from the Desktop or Start Menu.

### Method 2: Running from Source
1. **Prerequisites:**
   - Python 3.10+ (64-bit)
   - FFmpeg installed and available on system `PATH` (`ffmpeg -version`).

2. **Clone Repository:**
   ```bash
   git clone https://github.com/es1515/Mawj.git
   cd Mawj
   ```

3. **Set Up Virtual Environment:**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # Linux / macOS:
   source .venv/bin/activate
   ```

4. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Run Application:**
   ```bash
   python main.py
   ```

---

## Verification & Testing / الفحوصات والاختبارات

Run the automated test suite:
```bash
pytest tests -v
```

Run the complete 21-point pre-build verification:
```bash
python verify_pre_build.py
```

Run linter check (zero warnings policy):
```bash
pyflakes mawj main.py build_exe.py verify_pre_build.py tests installer
```

---

## Building Executables / بناء حزم التثبيت والملفات التنفيذية

1. **Build Core Application (`dist/Mawj.exe`):**
   ```bash
   python build_exe.py
   ```

2. **Build Official Windows Setup Installer (`dist/Mawj_Setup.exe`):**
   ```bash
   python installer/build_installer.py
   ```

---

## Security & Privacy / الأمان والخصوصية

Mawj is engineered with a strict **Privacy-First** architecture:
- 100% of audio analysis, speech recognition, and video rendering executes offline on your local device.
- No audio files, videos, or transcribed speech are uploaded to external servers.
- Safe to publish and share publicly on GitHub with zero hardcoded API keys or credentials.

---

## License / الترخيص

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for full details.
Developed with passion by **Eslam Ali (إسلام علي)**.

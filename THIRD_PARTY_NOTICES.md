# Third-Party Notices

Mawj (مَوْج) is © 2026 Eslam Ali and Mawj Contributors and is released under the
[MIT License](LICENSE). The official Windows builds bundle or download the
third-party components below. Each remains under its own license and belongs to
its respective authors.

| Component | Used for | License |
|---|---|---|
| [Qt 6](https://www.qt.io/) / [PyQt6](https://www.riverbankcomputing.com/software/pyqt/) | User interface | Qt: LGPL v3 · PyQt6: GPL v3 |
| [FFmpeg](https://ffmpeg.org/) (via [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg)) | Audio/video decoding and MP4 encoding | GPL v3 build (gyan.dev); imageio-ffmpeg: BSD-2-Clause |
| [PyAV](https://github.com/PyAV-Org/PyAV) | Reading media metadata and video frames | BSD-3-Clause (bundles LGPL FFmpeg libraries) |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Local speech-to-text | MIT |
| [CTranslate2](https://github.com/OpenNMT/CTranslate2) | Whisper inference engine | MIT |
| [Hugging Face Hub client](https://github.com/huggingface/huggingface_hub) | Model metadata lookup | Apache-2.0 |
| Whisper models ([Systran](https://huggingface.co/Systran), [mobiuslabsgmbh](https://huggingface.co/mobiuslabsgmbh)), downloaded on first use | Speech recognition weights | MIT |
| [NumPy](https://numpy.org/), [SciPy](https://scipy.org/) | Signal processing / FFT | BSD-3-Clause |
| [python-soundfile](https://github.com/bastibe/python-soundfile) / libsndfile | Audio file reading | BSD-3-Clause / LGPL-2.1 |
| [Pillow](https://python-pillow.org/) | Icon generation | MIT-CMU (HPND) |
| [SpeechRecognition](https://github.com/Uberi/speech_recognition) | Optional online Google Speech engine | BSD-3-Clause |
| [IBM Plex Sans Arabic](https://github.com/IBM/plex) (© IBM Corp., Reserved Font Name "Plex") | Interface and default subtitle font | SIL Open Font License 1.1 (`mawj/assets/fonts/OFL-IBMPlexSansArabic.txt`) |
| [Cairo font](https://github.com/Gue3bara/Cairo) | Alternative subtitle font | SIL Open Font License 1.1 (`mawj/assets/fonts/OFL-Cairo.txt`) |
| [PyInstaller](https://pyinstaller.org/) bootloader | Packaging | GPL v2 with bootloader exception |

## Notes on GPL components

* **PyQt6** is licensed under the GPL v3 (or a commercial license). Distributing
  the packaged Mawj executable therefore also means complying with the GPL v3
  for that binary distribution: the complete corresponding source code of Mawj
  is available at <https://github.com/es1515/Mawj>, and Mawj's own MIT-licensed
  source is GPL-compatible.
* **FFmpeg** is shipped as a separate, unmodified executable that Mawj runs as
  an independent program. Its source code is available from
  <https://ffmpeg.org/download.html> and the exact build from
  <https://www.gyan.dev/ffmpeg/builds/>.

If you believe a notice is missing or incorrect, please open an issue.

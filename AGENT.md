# AGENT.md - قواعد ومعايير مشروع "مَوْج | Mawj"

مرحبًا بك في ملف قواعد المشروع ومعاييره الهندسية. هذا الملف يحدد المبادئ الأساسية، المعايير التقنية، وقواعد الجودة التي يجب الالتزام بها طوال دورة حياة وتطوير المشروع.

---

## 1. نبذة عن المشروع (Project Overview)
**الاسم:** مَوْج (Mawj)  
**النوع:** تطبيق ديسكتوب عالي الأداء لإنشاء وتخصيص موجات الصوت البصرية (Audio Visualizer & Waveform Generator) مع دعم الترجمة التلقائية (Subtitles) ودمج الفيديو والصور، وتصدير مقاطع فيديو فائقة الجودة.  
**اللغات المدعومة:** ثنائي اللغة بالكامل (العربية RTL والإنجليزية LTR).

---

## 2. المبادئ والقواعد الأساسية (Core Principles)

### أ. اختبار كل ميزة والتأكد من عملها (Test-Driven & Verification First)
- **قاعدة ذهبية:** لا تعتبر أي ميزة مكتملة حتى يتم كتابة اختبار مؤتمت (Automated Unit/Integration Test) يؤكد عملها الفعلي وصحة مخرجاتها بدون أخطاء أو تحذيرات.
- يتم تشغيل طاقم الاختبارات وسكربت الفحص الشامل `verify_pre_build.py` قبل أي عملية بناء لضمان اجتياز جميع الفحوصات (100% pass rate).

### ب. السرعة والأداء العالي (High Performance & Smooth 60 FPS)
- استخدام هياكل بيانات سريعة تعتمد على `NumPy` لمعالجة الإشارات وتحويل فورييه السريع (FFT).
- تجنب الحسابات الثقيلة في مسار واجهة المستخدم (GUI Thread) واستخدام خيوط المعالجة الخلفية (`QThread` / `Worker`).
- استخدام رسم عالي النعومة (Antialiased QPainter) لتقديم حركة بصرية سلسة للموجات بمعدل 60 إطار في الثانية دون تقطيع.

### ج. التصميم الحديث وتخصيص عناصر النظام (Custom Frameless UI & Modern Widgets)
- اعتماد شريط عنوان مخصص بالكامل (Custom Frameless Title Bar) يحمل شعار التطبيق وأزرار الإغلاق والتكبير والتصغير وتغيير اللغة بتصميم فريد متناسق مع الواجهة الداكنة.
- تخصيص القوائم المنسدلة بالكامل (`ModernComboBox`) بتصميم زجاجي داكن وحواف دائرية وتوهج نيون وقوائم غير افتراضية.
- دعم كامل للغة العربية (RTL) واللغة الإنجليزية (LTR) مع سهولة التبديل الفوري بنقرة زر.
- دعم استعراض الخطوط المثبتة على نظام ويندوز لتخصيص الترجمة والنصوص بكل حرية.

### د. المعالجة الذكية للملفات (Media Pipeline)
- دعم رفع الملفات الصوتية بمختلف صيغها (MP3, WAV, AAC, FLAC, M4A, OGG).
- دعم رفع مقاطع الفيديو واستخراج مسار الصوت تلقائياً منها وتحليله بسلاسة عبر `FFmpeg`.
- دعم رفع الصور والفيديوهات كخلفية للموجة، مع الحفاظ على تزامن الصوت والصورة.

### هـ. تصدير الفيديو والتجميع كملف تنفيذي (Export & Executable)
- تصدير مقاطع الفيديو بجودة عالية بدقات ونسب أبعاد متعددة (16:9 يوتيوب، 9:16 تيك توك وريلز، 1:1 إنستغرام).
- تجميع التطبيق بالكامل كملف تنفيذي مستقل (`Mawj.exe`) مع دمج جميع مكتبات `PyQt6` والأصول ليعمل مباشرة بنقرة واحدة وبدون أي إغلاق مفاجئ.

---

### و. شاشة تقدم لكل عملية طويلة (Progress for Everything)
- أي عملية قد تستغرق أكثر من لحظة (تحميل وسائط، تحميل نموذج AI، استخراج كلام، تصدير، تحميل تحديث) تُشغَّل عبر
  `mawj.gui.progress_dialog.run_with_progress` وتبلغ عن تقدمها بـ `ProgressReporter` (`mawj/core/tasks.py`):
  خطوة/عدد الخطوات، نسبة، تفاصيل (ميجابايت/سرعة/إطارات/زمن)، وزر إلغاء فعّال (`TaskCancelled`).
- المحركات (core) لا تعتمد على Qt في الإبلاغ عن التقدم، وأي نص يظهر للمستخدم يُضاف بالعربية والإنجليزية في `config.py`.

### ز. الأمان أولاً (Security First)
- رقم الإصدار له مصدر واحد فقط: `mawj/__init__.py`. لا تكتب رقم إصدار في أي مكان آخر (يتحقق منه `scripts/check_release.py`).
- كل التحميلات تمر عبر `mawj/utils/downloader.py`: HTTPS فقط، قائمة مضيفين مسموحة، حد أقصى للحجم، وتحقق إلزامي من SHA-256 قبل الاستخدام.
- FFmpeg يُستدعى فقط عبر `mawj/utils/ffmpeg.py` (قائمة وسائط بدون shell، بدون نوافذ كونسول، مع تقدم وإلغاء).
- الملفات المؤقتة في مجلد الجلسة الخاص (`mawj/utils/paths.py`)، والسجلات في `%LOCALAPPDATA%\Mawj\logs`.
- لا يتم رفع صوت المستخدم لأي خدمة سحابية إلا باختياره الصريح وبعد تأكيد الخصوصية.
- المثبّت يثبت دائماً داخل مجلد `Mawj` مخصص، وأداة الإزالة تحذف فقط ما ثبّته البرنامج.

---

## 3. الهيكل المعماري للكود (Architecture Structure)

```text
Sound spectrum/
├── AGENT.md / README.md / CONTRIBUTING.md / SECURITY.md / CHANGELOG.md
├── LICENSE                  # MIT — © 2026 Eslam Ali and Mawj Contributors
├── main.py                  # نقطة الانطلاق (+ --version و --self-test)
├── build_exe.py             # بناء onedir إلى dist/Mawj/ مع بيانات الإصدار والمؤلف
├── verify_pre_build.py      # الفحص الشامل قبل البناء
├── requirements*.txt / constraints.txt
├── scripts/check_release.py # فحص اتساق الإصدار والـ CHANGELOG والـ tag
├── installer/
│   ├── install_core.py      # محرك التثبيت/الترقية/الإزالة الآمن (قابل للاختبار)
│   ├── setup_wizard.py      # واجهة المثبّت (GUI و --silent و --update)
│   ├── build_installer.py   # بناء dist/Mawj_Setup.exe
│   └── Mawj_Setup.iss       # بديل Inno Setup
├── mawj/
│   ├── __init__.py          # الإصدار وبيانات المؤلف (المصدر الوحيد)
│   ├── config.py            # الإعدادات والترجمات (AR/EN)
│   ├── core/                # audio_processor, subtitle_engine, model_manager, video_engine, video_player, tasks
│   ├── gui/                 # main_window, panels, progress_dialog, update_ui, about_dialog, theme...
│   ├── utils/               # ffmpeg, downloader, updater, paths, logging_setup, formatting, fonts, assets
│   └── visualizers/         # محركات الموجات السبعة
├── tests/                   # اختبارات pytest (وحدات، تكامل، واجهة، أمان التحميل، المثبّت)
└── .github/                 # CI و Release و CodeQL و Dependabot وقوالب المشاكل
```

---

## 4. إرشادات التطوير والتأكيد (Development Workflow)
1. `python -m pytest -q` و `python -m pyflakes mawj main.py build_exe.py verify_pre_build.py tests installer scripts` بدون أي خطأ أو تحذير.
2. `python verify_pre_build.py` لاجتياز الفحص الشامل.
3. `python build_exe.py` ثم `dist\Mawj\Mawj.exe --self-test` ثم `python installer/build_installer.py`.
4. الإصدار: عدّل `mawj/__init__.py` و `CITATION.cff` و `CHANGELOG.md` ثم `git tag vX.Y.Z` و `git push origin main vX.Y.Z` — الباقي يتم تلقائياً عبر GitHub Actions.

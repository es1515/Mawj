"""
Configuration and Localization for Mawj (مَوْج)
Provides settings, translations (Arabic & English), color palettes, and presets.
"""

from dataclasses import dataclass, field
from typing import List

import mawj as _meta


APP_NAME = _meta.__app_name__
APP_NAME_AR = _meta.__app_name_ar__
APP_SUBTITLE = "Ultra-Fast Audio Visualizer & Subtitles Studio"
APP_SUBTITLE_AR = "استوديو الموجات الصوتية والترجمة فائق السرعة"
# Single source of truth lives in mawj/__init__.py — never hardcode the version elsewhere.
APP_VERSION = _meta.__version__
AUTHOR_NAME = _meta.__author__
AUTHOR_NAME_AR = _meta.__author_ar__
COPYRIGHT_HOLDERS = _meta.__copyright_holders__
COPYRIGHT_NOTICE = _meta.__copyright__
GITHUB_REPO_OWNER = _meta.__github_owner__
GITHUB_REPO_NAME = _meta.__github_repo__
GITHUB_REPO_URL = _meta.__url__

# Color Themes & Palettes
PRESET_GRADIENTS = {
    "neon_cyan_purple": {
        "name_en": "Neon Horizon (Cyan - Purple)",
        "name_ar": "أفق النيون (سماوي - بنفسجي)",
        "colors": ["#00F2FE", "#4FACFE", "#9B51E0"],
    },
    "sunset_glow": {
        "name_en": "Sunset Glow (Orange - Magenta)",
        "name_ar": "وهج الغروب (برتقالي - أرجواني)",
        "colors": ["#FF416C", "#FF4B2B", "#F9D423"],
    },
    "emerald_matrix": {
        "name_en": "Cyber Emerald (Neon Green - Teal)",
        "name_ar": "الزمرد السيبراني (أخضر نيون - تركواز)",
        "colors": ["#00F5A0", "#00D9F5", "#0072FF"],
    },
    "electric_gold": {
        "name_en": "Electric Gold (Gold - Amber)",
        "name_ar": "الذهب الكهربائي (ذهبي - عنبر)",
        "colors": ["#FFE000", "#799F0C", "#F7971E"],
    },
    "pure_plasma": {
        "name_en": "Plasma Violet (Violet - Pink)",
        "name_ar": "بلازما بنفسجية (بنفسجي - وردي)",
        "colors": ["#8A2BE2", "#DA70D6", "#FF1493"],
    },
    "clean_white": {
        "name_en": "Studio Monochrome (Ice White)",
        "name_ar": "أبيض ناصع (أحادي استوديو)",
        "colors": ["#FFFFFF", "#E0E7FF", "#A5B4FC"],
    },
}

ASPECT_RATIOS = {
    "auto": (0, 0),         # Dynamic / Matches loaded image resolution
    "16:9": (1920, 1080),   # YouTube, Desktop Landscape
    "9:16": (1080, 1920),   # TikTok, Reels, Shorts Portrait
    "1:1": (1080, 1080),    # Instagram Square
    "4:5": (1080, 1350),    # Instagram Portrait
    "21:9": (2560, 1080),   # Ultrawide Cinematic
}

WAVEFORM_STYLES = [
    ("neon_bars", "Neon Bars", "أعمدة نيون"),
    ("rounded_bars", "Rounded EQ", "أعمدة دائرية"),
    ("smooth_curve", "Smooth Fluid Wave", "منحنى مائي انسيابي"),
    ("radial_circle", "Radial Spectrum", "طيف دائري نبضي"),
    ("double_mirror", "Dual Horizon Mirror", "أفق مزدوج متطابق"),
    ("particle_cloud", "Particle Cloud", "سحابة جزيئات صوتية"),
    ("laser_grid", "Cyberpunk Laser", "خطوط ليزر سايبورغ"),
]

def ui_label(text: str) -> str:
    """Escape '&' for buttons, tabs and group titles, where Qt would turn it into a shortcut marker."""
    return text.replace("&", "&&")


# Complete Bilingual Translations (Arabic RTL & English LTR)
TRANSLATIONS = {
    "en": {
        "app_title": "Mawj | Audio Visualizer & Subtitles Studio",
        "file_section": "1. Media Source",
        "load_audio": "Audio File",
        "load_video": "Video File (Auto Extract)",
        "load_background": "Background (Image / Video)",
        "no_audio_loaded": "No audio selected yet",
        "no_bg_loaded": "Default Dark Glass Canvas",
        "audio_loaded": "Audio: {name} ({duration:.1f}s)",
        "bg_loaded": "Background: {name}",
        "waveform_section": "2. Waveform Style & Appearance",
        "enable_waveform": "Enable Waveform Visualizer",
        "style_label": "Waveform Style:",
        "preset_color_label": "Color Palette:",
        "bar_count_label": "Detail / Bars Count:",
        "smoothness_label": "Smoothness (Fluidity):",
        "glow_intensity_label": "Neon Glow Intensity:",
        "waveform_pos_size": "3. Position & Size",
        "pos_x_label": "Horizontal (X %):",
        "pos_y_label": "Vertical (Y %):",
        "width_label": "Width (%):",
        "height_label": "Height (%):",
        "align_bottom": "Bottom",
        "align_center": "Center",
        "align_top": "Top",
        "subtitles_section": "4. Subtitles & Typography",
        "subtitle_lines_section": "Subtitle Lines & Timing",
        "enable_subtitles": "Enable Subtitles Overlay",
        "stt_engine_label": "STT Engine:",
        "engine_whisper": "Whisper AI (Local / Deep Arabic)",
        "engine_google": "Google Speech (Online API)",
        "whisper_model_label": "AI Model:",
        "model_base": "Base (Fast & Lightweight ~145MB)",
        "model_small": "Small (Accurate / Recommended ~460MB)",
        "model_medium": "Medium (Pro Deep Understanding ~1.5GB)",
        "model_large": "Large-v3 Turbo (Ultra SOTA ~1.6GB)",
        "auto_transcribe": "Auto Transcribe (AI Speech-to-Text)",
        "import_srt": "Import .SRT / .VTT",
        "export_srt": "Export .SRT",
        "font_family_label": "Font:",
        "font_size_label": "Font Size:",
        "font_color_label": "Text Color:",
        "font_stroke_label": "Outline Color:",
        "subtitle_style_label": "Subtitle Style:",
        "sub_style_clean": "Clean Minimalist",
        "sub_style_boxed": "Glassmorphic Box",
        "sub_style_glow": "Neon Glow Outline",
        "sub_style_karaoke": "Karaoke Highlight",
        "sub_pos_y_label": "Subtitle Y (%):",
        "export_section": "5. Render & Export Video",
        "aspect_ratio_label": "Aspect Ratio:",
        "aspect_auto": "Auto (Match Image)",
        "aspect_16_9": "16:9 (Landscape - YouTube, PC)",
        "aspect_9_16": "9:16 (Portrait - TikTok, Reels, Shorts)",
        "aspect_1_1": "1:1 (Square - Instagram)",
        "aspect_4_5": "4:5 (Portrait - Instagram)",
        "aspect_21_9": "21:9 (Ultrawide - Cinematic)",
        "resolution_label": "Resolution:",
        "fps_label": "FPS:",
        "export_button": "Render Video (MP4)",
        "playback_play": "Play",
        "playback_pause": "Pause",
        "playback_stop": "Stop",
        "preview_tip": "Drag the waveform or subtitles in preview to position them interactively!",
        "lang_toggle": "العربية",
        "rendering": "Rendering Video: {percent}%",
        "render_complete": "Render finished successfully! Saved to: {path}",
        "render_error": "Render failed: {error}",
        "transcribing": "Transcribing speech from audio... Please wait.",
        "transcribe_success": "Transcription finished ({count} segments added)!",
        "transcribe_fail": "Transcription could not detect speech or network error. You can add lines manually or import an SRT file.",
        "add_subtitle_line": "Add Line",
        "delete_subtitle_line": "Delete Line",
        "sub_col_start": "Start (s)",
        "sub_col_end": "End (s)",
        "sub_col_text": "Spoken Text",
        "status_ready": "Ready",
        "choose_color": "Pick Color",
        "open_video": "Open Video File",
        "open_folder": "Open Folder",
        "guide_button": "Guide & About",
        "developed_by": "Developed by Eslam Ali",
        "about_title": "About Mawj",
        "check_updates": "Check for Updates",
        "checking_updates": "Checking for updates...",
        "up_to_date": "You are using the latest version of Mawj (v{version}).",
        "update_available": "New update available: v{version}!",
        "download_update": "Download Update",
        "update_check_failed": "Could not check for updates. Please check your internet connection.",
        "guide_what_title": "What Mawj Offers",
        "guide_how_title": "Quick Start Guide",
    },
    "ar": {
        "app_title": "مَوْج | استوديو الموجات الصوتية والترجمة الحديثة",
        "file_section": "١. مصدر الوسائط والملفات",
        "load_audio": "رفع ملف صوت",
        "load_video": "رفع فيديو (استخراج الصوت تلقائياً)",
        "load_background": "خلفية (صورة أو فيديو)",
        "no_audio_loaded": "لم يتم اختيار ملف صوتي بعد",
        "no_bg_loaded": "خلفية داكنة افتراضية",
        "audio_loaded": "الصوت: {name} ({duration:.1f} ثانية)",
        "bg_loaded": "الخلفية: {name}",
        "waveform_section": "٢. شكل ومظهر موجة الصوت",
        "enable_waveform": "تفعيل ظهور موجة الصوت",
        "style_label": "نمط الموجة:",
        "preset_color_label": "لوحة الألوان:",
        "bar_count_label": "عدد الأعمدة / الدقة:",
        "smoothness_label": "انسيابية ونعومة الحركة:",
        "glow_intensity_label": "شدة توهج النيون:",
        "waveform_pos_size": "٣. الموقع والأبعاد والحجم",
        "pos_x_label": "الموقع الأفقي (س %):",
        "pos_y_label": "الموقع الرأسي (ص %):",
        "width_label": "العرض (%):",
        "height_label": "الارتفاع (%):",
        "align_bottom": "أسفل",
        "align_center": "وسط",
        "align_top": "أعلى",
        "subtitles_section": "٤. الترجمة والخطوط",
        "subtitle_lines_section": "سطور الترجمة وتوقيتها",
        "enable_subtitles": "تفعيل ظهور الترجمة (Subtitles)",
        "stt_engine_label": "محرك استخراج الكلام:",
        "engine_whisper": "Whisper AI (محلي بالذكاء الاصطناعي - دقة فائقة)",
        "engine_google": "Google Speech (سحابي عبر الإنترنت)",
        "whisper_model_label": "دقة نموذج الذكاء الاصطناعي:",
        "model_base": "Base (سريع وخفيف ~145 ميجابايت)",
        "model_small": "Small (دقة عالية موصى به للعربية ~460 ميجابايت)",
        "model_medium": "Medium (فائق الدقة وفهم لغوي عميق ~1.5 جيجابايت)",
        "model_large": "Large-v3 Turbo (الأعلى كفاءة في العالم ~1.6 جيجابايت)",
        "auto_transcribe": "توليد تلقائي للكلام (AI Speech-to-Text)",
        "import_srt": "استيراد ملف SRT / VTT",
        "export_srt": "تصدير ملف SRT",
        "font_family_label": "نوع الخط (خطوط ويندوز):",
        "font_size_label": "حجم الخط:",
        "font_color_label": "لون النص:",
        "font_stroke_label": "لون التحديد (Outline):",
        "subtitle_style_label": "نمط ظهور الترجمة:",
        "sub_style_clean": "بسيط وأنيق",
        "sub_style_boxed": "صندوق زجاجي داكن",
        "sub_style_glow": "توهج نيون مشع",
        "sub_style_karaoke": "كاريوكي (تمييز الكلمات)",
        "sub_pos_y_label": "ارتفاع النص (ص %):",
        "export_section": "٥. المعالجة وتصدير الفيديو",
        "aspect_ratio_label": "أبعاد ونسبة العرض:",
        "aspect_auto": "تلقائي (مطابقة أبعاد الصورة)",
        "aspect_16_9": "16:9 (أفقي عريض - يوتيوب والكمبيوتر)",
        "aspect_9_16": "9:16 (طولي - تيك توك، ريلز، شورتس)",
        "aspect_1_1": "1:1 (مربع - إنستغرام)",
        "aspect_4_5": "4:5 (طولي - إنستغرام)",
        "aspect_21_9": "21:9 (سينمائي عريض)",
        "resolution_label": "الجودة:",
        "fps_label": "معدل الإطارات:",
        "export_button": "تصدير الفيديو النهائي (MP4)",
        "playback_play": "تشغيل",
        "playback_pause": "إيقاف مؤقت",
        "playback_stop": "إيقاف",
        "preview_tip": "يمكنك سحب الموجة أو النصوص بالفأرة مباشرة داخل المعاينة لتحديد مكانها بدقة!",
        "lang_toggle": "English",
        "rendering": "جاري معالجة وتصدير الفيديو: {percent}%",
        "render_complete": "تم تصدير الفيديو بنجاح! تم الحفظ في: {path}",
        "render_error": "حدث خطأ أثناء التصدير: {error}",
        "transcribing": "جاري التعرف على الصوت واستخراج الكلام... يُرجى الانتظار",
        "transcribe_success": "تم استخراج الكلام بنجاح (تمت إضافة {count} مقطع ترجمة)!",
        "transcribe_fail": "تعذر التقاط الكلام التلقائي أو لا يوجد اتصال. يمكنك كتابة وتعديل النصوص يدوياً أو استيراد ملف SRT.",
        "add_subtitle_line": "إضافة سطر",
        "delete_subtitle_line": "حذف السطر",
        "sub_col_start": "البداية (ث)",
        "sub_col_end": "النهاية (ث)",
        "sub_col_text": "النص المنطوق",
        "status_ready": "جاهز",
        "choose_color": "اختر اللون",
        "open_video": "تشغيل الفيديو",
        "open_folder": "فتح المجلد",
        "guide_button": "دليل واستخدام البرنامج",
        "developed_by": "تم التطوير بواسطة إسلام علي",
        "about_title": "دليل ومعلومات مَوْج",
        "check_updates": "التحقق من التحديثات",
        "checking_updates": "جاري فحص التحديثات المتاحة...",
        "up_to_date": "أنت تستخدم أحدث إصدار من مَوْج (v{version}).",
        "update_available": "يتوفر إصدار جديد أحدث: v{version}!",
        "download_update": "تحميل التحديث الآن",
        "update_check_failed": "تعذر التحقق من التحديثات. يرجى التأكد من اتصال الإنترنت.",
        "guide_what_title": "ماذا يقدم برنامج مَوْج؟",
        "guide_how_title": "دليل الاستخدام السريع",
    },
}


# Progress screens, AI model downloads, export pipeline and secure updates
TRANSLATIONS["en"].update({
    "developed_by": "Created by Eslam Ali • Mawj Contributors",
    "copyright_line": "© 2026 Eslam Ali & Mawj Contributors • MIT License",
    "progress_cancel": "Cancel",
    "progress_cancelling": "Cancelling...",
    "progress_step": "Step {index} of {count}",
    "progress_elapsed": "Elapsed {elapsed}",
    "progress_remaining": "~{eta} left",
    "progress_working": "Working...",
    "task_cancelled": "Operation cancelled.",
    "load_media_title": "Loading Media",
    "stage_extract_audio": "Extracting audio track",
    "stage_decode_audio": "Decoding audio",
    "stage_analyze_audio": "Analyzing audio",
    "load_failed": "Could not load the file:\n{error}",
    "transcribe_title": "AI Speech-to-Text",
    "stage_check_model": "Checking AI model",
    "stage_download_model": "Downloading AI model ({model})",
    "stage_load_model": "Loading AI model into memory",
    "stage_transcribe": "Transcribing speech",
    "stage_upload_google": "Sending audio to Google Speech",
    "google_privacy_title": "Online Speech Recognition",
    "google_privacy_msg": (
        "Google Speech uploads your audio to Google's servers over the internet.\n"
        "Whisper (local) keeps everything on your device.\n\nContinue with Google Speech?"
    ),
    "export_title": "Rendering Video",
    "stage_prepare_audio": "Preparing audio",
    "stage_analyze_spectrum": "Analyzing spectrum",
    "stage_render_frames": "Rendering frames",
    "stage_finalize": "Finalizing video file",
    "render_frames_detail": "Frame {current} / {total} • {fps} fps",
    "update_title": "Mawj Update",
    "stage_download_update": "Downloading update v{version}",
    "update_ready_restart": "The update was downloaded and verified.\nMawj will now close and the installer will start.",
    "update_verify_failed": "Security check failed: {error}\nThe file was deleted and nothing was installed.",
    "update_no_checksum": "This release has no published SHA-256 checksum, so it cannot be installed automatically.\nOpening the release page instead.",
    "update_no_releases": "No releases have been published yet. You are running v{version}.",
    "update_rate_limited": "GitHub's rate limit was reached. Please try again in a few minutes.",
    "update_auto_check": "Check for updates automatically on startup",
    "update_later": "Later",
    "update_skip": "Skip This Version",
    "update_now": "Update Now",
    "update_notes": "What's new",
    "update_dev_mode": "You are running Mawj from source. Use git pull, or download the installer from the release page.",
    "open_release_page": "Open Release Page",
    "current_version": "Current version: v{version}",
})

TRANSLATIONS["ar"].update({
    "developed_by": "من تطوير إسلام علي • ومساهمي مَوْج",
    "copyright_line": "© 2026 إسلام علي ومساهمو مَوْج • رخصة MIT",
    "progress_cancel": "إلغاء",
    "progress_cancelling": "جاري الإلغاء...",
    "progress_step": "الخطوة {index} من {count}",
    "progress_elapsed": "الوقت المنقضي {elapsed}",
    "progress_remaining": "متبقٍ تقريباً {eta}",
    "progress_working": "جاري العمل...",
    "task_cancelled": "تم إلغاء العملية.",
    "load_media_title": "تحميل الوسائط",
    "stage_extract_audio": "استخراج المسار الصوتي",
    "stage_decode_audio": "فك ترميز الصوت",
    "stage_analyze_audio": "تحليل الصوت",
    "load_failed": "تعذر تحميل الملف:\n{error}",
    "transcribe_title": "استخراج الكلام بالذكاء الاصطناعي",
    "stage_check_model": "فحص نموذج الذكاء الاصطناعي",
    "stage_download_model": "تحميل نموذج الذكاء الاصطناعي ({model})",
    "stage_load_model": "تحميل النموذج في الذاكرة",
    "stage_transcribe": "استخراج الكلام",
    "stage_upload_google": "إرسال الصوت إلى Google Speech",
    "google_privacy_title": "التعرف على الكلام عبر الإنترنت",
    "google_privacy_msg": (
        "محرك Google Speech يرفع ملفك الصوتي إلى خوادم جوجل عبر الإنترنت.\n"
        "أما Whisper (المحلي) فيبقي كل شيء على جهازك.\n\nهل تريد المتابعة باستخدام Google Speech؟"
    ),
    "export_title": "تصدير الفيديو",
    "stage_prepare_audio": "تجهيز الصوت",
    "stage_analyze_spectrum": "تحليل الطيف الصوتي",
    "stage_render_frames": "رسم الإطارات",
    "stage_finalize": "إنهاء ملف الفيديو",
    "render_frames_detail": "الإطار {current} / {total} • {fps} إطار/ث",
    "update_title": "تحديث مَوْج",
    "stage_download_update": "تحميل التحديث v{version}",
    "update_ready_restart": "تم تحميل التحديث والتحقق من سلامته.\nسيتم إغلاق مَوْج الآن وتشغيل المثبّت.",
    "update_verify_failed": "فشل فحص الأمان: {error}\nتم حذف الملف ولم يتم تثبيت أي شيء.",
    "update_no_checksum": "هذا الإصدار لا يحتوي على بصمة SHA-256 منشورة، لذلك لا يمكن تثبيته تلقائياً.\nسيتم فتح صفحة الإصدار بدلاً من ذلك.",
    "update_no_releases": "لم يتم نشر أي إصدار بعد. أنت تستخدم v{version}.",
    "update_rate_limited": "تم الوصول للحد المسموح من طلبات GitHub. حاول مرة أخرى بعد دقائق.",
    "update_auto_check": "التحقق من التحديثات تلقائياً عند تشغيل البرنامج",
    "update_later": "لاحقاً",
    "update_skip": "تخطي هذا الإصدار",
    "update_now": "حدّث الآن",
    "update_notes": "ما الجديد",
    "update_dev_mode": "أنت تشغّل مَوْج من الكود المصدري. استخدم git pull أو حمّل المثبّت من صفحة الإصدار.",
    "open_release_page": "فتح صفحة الإصدار",
    "current_version": "الإصدار الحالي: v{version}",
})


@dataclass
class VisualizerSettings:
    """Settings controlling the audio visualizer appearance and behavior."""
    enabled: bool = True
    style: str = "neon_bars"
    color_preset: str = "neon_cyan_purple"
    custom_colors: List[str] = field(default_factory=lambda: ["#00F2FE", "#9B51E0"])
    bar_count: int = 48
    smoothness: float = 0.65  # 0.0 to 0.95
    glow_intensity: float = 0.8
    # Placement relative to canvas (0 to 100 percent)
    pos_x: float = 50.0  # Center X
    pos_y: float = 80.0  # Near bottom Y
    width: float = 80.0  # 80% width
    height: float = 24.0 # 24% height


@dataclass
class SubtitleSettings:
    """Settings controlling subtitles rendering."""
    enabled: bool = True
    font_family: str = "IBM Plex Sans Arabic"
    font_size: int = 36
    font_bold: bool = True
    text_color: str = "#FFFFFF"
    stroke_color: str = "#000000"
    stroke_width: int = 3
    box_color: str = "#00000088"
    style: str = "sub_style_boxed"
    pos_y: float = 62.0  # Above the waveform (which sits at the bottom) so they never overlap
    stt_engine: str = "whisper"  # "whisper" or "google"
    whisper_model: str = "small"  # "base", "small", "medium", "large-v3-turbo"


@dataclass
class ExportSettings:
    """Settings for rendering and exporting video."""
    aspect_ratio: str = "16:9"  # "16:9", "9:16", "1:1"
    width: int = 1920
    height: int = 1080
    fps: int = 60
    bitrate_kbps: int = 8000


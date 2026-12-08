"""
CYS MediaConverter - Modern Desktop GUI (Pro Edition)
Multi-mode conversion:
1. Video to MP4 (Default Mode): WebM, MKV, MOV, HEVC/H.265, AVI -> MP4 H.264 / H.265
   - Resolution presets: 1080p, 720p, 4K, Original
   - Video Bitrate presets (clear, non-ambiguous labels)
   - Framerate (30 FPS, 60 FPS, Original)
   - Video Codec: H.264 Universal vs H.265 HEVC
   - Custom sequential naming: stream -> stream_1, stream_2...
2. Audio to MP3: WAV, AAC, FLAC, M4A, OGG -> MP3 (Clarity EQ, Loudness Normalization, 128k Default)
3. Image Compression (YouTube Thumbnail Ready): JPG, PNG, WebP -> Optimized (<2MB, <1MB, <500KB)
4. Extract Audio: Video -> High Quality MP3
- Modern ChannelHub-inspired sleek dark styling (#090b10, #0e111a, #141824, subtle #1e2436 borders)
- Segoe UI modern typography & dark combobox styling
- Automatic 'output' subfolder destination default
- Symmetrical 2x3 settings layout with pixel-perfect alignment
- Drag & Drop support
"""

import os
import sys
import time
import re
import threading
from pathlib import Path
from typing import List, Dict, Any, Optional

import customtkinter as ctk
from tkinter import filedialog, messagebox
from PIL import Image

try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    HAS_DND = True
except ImportError:
    HAS_DND = False

from converter_engine import (
    MediaConverter,
    AUDIO_PRESETS,
    VIDEO_RESOLUTIONS,
    VIDEO_FPS_OPTIONS,
    VIDEO_CODECS,
    IMAGE_TARGET_SIZES,
    IMAGE_RESOLUTIONS,
    IMAGE_FORMATS,
    IMAGE_QUALITY_PRESETS,
    SUPPORTED_EXTENSIONS,
    AUDIO_EXTENSIONS,
    VIDEO_EXTENSIONS,
    IMAGE_EXTENSIONS,
    format_bytes,
    format_duration,
    resolve_output_path
)

# Force Dark Mode
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

# Typography definitions (matching modern Windows 10/11 apps & ChannelHub)
FONT_FAMILY_TITLE = "Segoe UI"
FONT_FAMILY_BODY = "Segoe UI"

# Sleek Dark Palette (ChannelHub Inspired)
THEME_BG = "#090b10"
THEME_HEADER = "#0d1017"
THEME_CARD = "#0f121a"
THEME_CARD_HEADER = "#151924"
THEME_ROW = "#121520"
THEME_ROW_ALT = "#10131d"
THEME_BORDER = "#1c2232"
THEME_BORDER_LIGHT = "#252d42"

TEXT_PRIMARY = "#f1f5f9"
TEXT_SECONDARY = "#94a3b8"
TEXT_MUTED = "#64748b"

ACCENT_PRIMARY = "#2563eb"
ACCENT_HOVER = "#1d4ed8"
ACCENT_CYAN = "#38bdf8"
ACCENT_GREEN = "#34d399"
ACCENT_AMBER = "#f59e0b"
ACCENT_RED = "#ef4444"

# Standard ComboBox style removing jarring bright-blue button blocks
COMBOBOX_STYLE = {
    "fg_color": "#131622",
    "border_color": "#23293a",
    "border_width": 1,
    "button_color": "#1c2130",
    "button_hover_color": "#272f44",
    "dropdown_fg_color": "#131622",
    "dropdown_hover_color": "#232a3c",
    "dropdown_text_color": "#f1f5f9",
    "text_color": "#f1f5f9",
    "corner_radius": 6,
    "height": 32,
    "font": (FONT_FAMILY_BODY, 12)
}

ENTRY_STYLE = {
    "fg_color": "#131622",
    "border_color": "#23293a",
    "border_width": 1,
    "text_color": "#f1f5f9",
    "placeholder_text_color": "#64748b",
    "corner_radius": 6,
    "height": 32,
    "font": (FONT_FAMILY_BODY, 12)
}

# Base class with TkinterDnD if available
if HAS_DND:
    class BaseWindow(ctk.CTk, TkinterDnD.DnDWrapper):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.TkdndVersion = TkinterDnD._require(self)
else:
    class BaseWindow(ctk.CTk):
        pass


class MediaConverterApp(BaseWindow):
    def __init__(self):
        super().__init__()

        self.title("CYS MediaConverter")
        self.geometry("1080x770")
        self.minsize(980, 680)
        self.configure(fg_color=THEME_BG)

        # Base directory for assets
        self.base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))

        # Set window icon
        icon_ico = self.base_dir / "app_icon.ico"
        if not icon_ico.exists():
            icon_ico = Path(__file__).resolve().parent / "app_icon.ico"
        if icon_ico.exists():
            try:
                self.iconbitmap(str(icon_ico))
            except Exception:
                pass

        # Load logo image for header
        self.logo_image = None
        icon_png = self.base_dir / "app_icon.png"
        if not icon_png.exists():
            icon_png = Path(__file__).resolve().parent / "app_icon.png"
        if icon_png.exists():
            try:
                pil_img = Image.open(icon_png)
                self.logo_image = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(28, 28))
            except Exception:
                pass

        # App State
        self.converter = MediaConverter()
        self.file_queue: List[Dict[str, Any]] = []
        self.is_converting = False
        self.cancel_requested = False

        # Output folder state (Default: auto subfolder 'output' in source directory)
        self.auto_output_subfolder = True
        self.custom_output_dir: Optional[str] = None
        self.last_output_dir: Optional[str] = None

        # Default mode: Video to MP4
        self.current_mode = "video"  # "video", "audio", "image", "extract"

        self._init_ui()
        self._setup_dnd()

        # Set default active mode to Video to MP4
        self.mode_switcher.set("🎬 Video to MP4")
        self._show_video_panel()

        # Pre-initialize audio defaults for when user switches
        self._apply_audio_preset("music_balanced")

    def _init_ui(self):
        self.grid_rowconfigure(2, weight=1)  # Table expands
        self.grid_columnconfigure(0, weight=1)

        # -------------------------------------------------------------
        # 1. HEADER (Sleek Dark, Cypress Studio Identity)
        # -------------------------------------------------------------
        header_frame = ctk.CTkFrame(self, corner_radius=0, fg_color=THEME_HEADER, height=66)
        header_frame.grid(row=0, column=0, sticky="ew", padx=0, pady=0)
        header_frame.grid_columnconfigure(0, weight=1)

        header_content = ctk.CTkFrame(header_frame, fg_color="transparent")
        header_content.pack(fill="x", padx=22, pady=11)

        # Logo and Title Box
        title_box = ctk.CTkFrame(header_content, fg_color="transparent")
        title_box.pack(side="left")

        if self.logo_image:
            lbl_logo = ctk.CTkLabel(title_box, text="", image=self.logo_image)
            lbl_logo.pack(side="left", padx=(0, 10))

        lbl_icon_title = ctk.CTkLabel(
            title_box,
            text="CYS MediaConverter",
            font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=18, weight="bold"),
            text_color=TEXT_PRIMARY
        )
        lbl_icon_title.pack(side="left")

        badge_pro = ctk.CTkLabel(
            title_box,
            text="PRO v2.2",
            font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=11, weight="bold"),
            text_color=ACCENT_CYAN,
            fg_color="#172033",
            corner_radius=4,
            padx=8,
            pady=2
        )
        badge_pro.pack(side="left", padx=(10, 0))

        # Mode Selector Segmented Tabs
        self.mode_switcher = ctk.CTkSegmentedButton(
            header_content,
            values=["🎬 Video to MP4", "🎵 Audio to MP3", "🖼️ Kompres Gambar", "🎙️ Ekstrak Audio"],
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12, weight="bold"),
            selected_color=ACCENT_PRIMARY,
            selected_hover_color=ACCENT_HOVER,
            unselected_color="#141824",
            unselected_hover_color="#1e2436",
            text_color=TEXT_PRIMARY,
            corner_radius=6,
            command=self._on_mode_changed
        )
        self.mode_switcher.pack(side="right")

        # -------------------------------------------------------------
        # 2. ACTION BAR (Add Files, Folder, Clear, Queue stats)
        # -------------------------------------------------------------
        action_frame = ctk.CTkFrame(self, fg_color="transparent")
        action_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(12, 6))
        action_frame.grid_columnconfigure(4, weight=1)

        self.btn_add_files = ctk.CTkButton(
            action_frame,
            text="➕  Tambah File",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=13, weight="bold"),
            command=self._action_add_files,
            width=135,
            height=34,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_HOVER,
            corner_radius=6
        )
        self.btn_add_files.grid(row=0, column=0, padx=(0, 10), pady=0)

        self.btn_add_folder = ctk.CTkButton(
            action_frame,
            text="📁  Tambah Folder",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=13, weight="bold"),
            command=self._action_add_folder,
            width=140,
            height=34,
            fg_color="#123b5c",
            hover_color="#184f7d",
            text_color="#bae6fd",
            corner_radius=6
        )
        self.btn_add_folder.grid(row=0, column=1, padx=(0, 10), pady=0)

        self.btn_clear_all = ctk.CTkButton(
            action_frame,
            text="🗑️  Bersihkan Daftar",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12),
            command=self._action_clear_all,
            width=140,
            height=34,
            fg_color="#191d2a",
            hover_color="#242a3c",
            text_color=TEXT_SECONDARY,
            corner_radius=6
        )
        self.btn_clear_all.grid(row=0, column=2, padx=(0, 10), pady=0)

        # Mode indicator badge
        self.lbl_mode_badge = ctk.CTkLabel(
            action_frame,
            text="Mode: Video MP4",
            font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"),
            text_color=ACCENT_GREEN,
            fg_color="#122324",
            corner_radius=4,
            padx=10,
            pady=4
        )
        self.lbl_mode_badge.grid(row=0, column=3, padx=(10, 0), pady=0)

        self.lbl_queue_count = ctk.CTkLabel(
            action_frame,
            text="Antrean: 0 file (0 B)",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12, weight="bold"),
            text_color=TEXT_SECONDARY
        )
        self.lbl_queue_count.grid(row=0, column=4, padx=5, pady=0, sticky="e")

        # -------------------------------------------------------------
        # 3. QUEUE TABLE (STRICT PIXEL-PERFECT ALIGNMENT)
        # -------------------------------------------------------------
        list_container = ctk.CTkFrame(
            self,
            corner_radius=8,
            fg_color=THEME_CARD,
            border_width=1,
            border_color=THEME_BORDER
        )
        list_container.grid(row=2, column=0, sticky="nsew", padx=20, pady=5)
        list_container.grid_rowconfigure(1, weight=1)
        list_container.grid_columnconfigure(0, weight=1)

        # Table Header
        self.table_header = ctk.CTkFrame(
            list_container,
            height=38,
            corner_radius=6,
            fg_color=THEME_CARD_HEADER
        )
        self.table_header.pack(fill="x", padx=(14, 25), pady=(8, 4))
        self.table_header.grid_columnconfigure(0, weight=1)
        self.table_header.grid_columnconfigure(1, weight=0, minsize=110)
        self.table_header.grid_columnconfigure(2, weight=0, minsize=120)
        self.table_header.grid_columnconfigure(3, weight=0, minsize=110)
        self.table_header.grid_columnconfigure(4, weight=0, minsize=90)
        self.table_header.grid_columnconfigure(5, weight=0, minsize=50)

        h_font = ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold")
        h_color = TEXT_SECONDARY

        ctk.CTkLabel(self.table_header, text="Nama File", font=h_font, text_color=h_color, anchor="w").grid(row=0, column=0, sticky="ew", padx=(12, 0), pady=6)
        ctk.CTkLabel(self.table_header, text="Ukuran Asal", font=h_font, text_color=h_color, width=110, anchor="center").grid(row=0, column=1, pady=6)
        ctk.CTkLabel(self.table_header, text="Status", font=h_font, text_color=h_color, width=120, anchor="center").grid(row=0, column=2, pady=6)
        self.lbl_hdr_result = ctk.CTkLabel(self.table_header, text="Ukuran MP4", font=h_font, text_color=h_color, width=110, anchor="center")
        self.lbl_hdr_result.grid(row=0, column=3, pady=6)
        ctk.CTkLabel(self.table_header, text="Hemat", font=h_font, text_color=h_color, width=90, anchor="center").grid(row=0, column=4, pady=6)
        ctk.CTkLabel(self.table_header, text="Aksi", font=h_font, text_color=h_color, width=50, anchor="center").grid(row=0, column=5, pady=6)

        # Scrollable rows list
        self.scroll_list = ctk.CTkScrollableFrame(
            list_container,
            corner_radius=6,
            fg_color="transparent"
        )
        self.scroll_list.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        # Empty state display
        self.empty_frame = ctk.CTkFrame(self.scroll_list, fg_color="transparent")
        self.empty_frame.pack(expand=True, fill="both", pady=65)

        lbl_empty_icon = ctk.CTkLabel(self.empty_frame, text="🎬", font=ctk.CTkFont(size=38))
        lbl_empty_icon.pack()

        self.lbl_empty_title = ctk.CTkLabel(
            self.empty_frame,
            text="Belum ada file dalam antrean",
            font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=14, weight="bold"),
            text_color=TEXT_PRIMARY
        )
        self.lbl_empty_title.pack(pady=(6, 4))

        self.lbl_empty_desc = ctk.CTkLabel(
            self.empty_frame,
            text="Tarik & Lepas (Drag & Drop) file video, gambar, atau audio langsung ke sini\natau klik tombol '+ Tambah File' di atas.",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12),
            text_color=TEXT_MUTED
        )
        self.lbl_empty_desc.pack()

        # -------------------------------------------------------------
        # 4. CONFIGURATION PANEL (Video vs Audio vs Image Controls, Symmetrical 2x3 Grid)
        # -------------------------------------------------------------
        self.settings_frame = ctk.CTkFrame(
            self,
            corner_radius=8,
            fg_color=THEME_CARD,
            border_width=1,
            border_color=THEME_BORDER
        )
        self.settings_frame.grid(row=3, column=0, sticky="ew", padx=20, pady=6)
        self.settings_frame.grid_columnconfigure(0, weight=1)

        # Build sub-panels
        self._build_video_settings_panel()
        self._build_audio_settings_panel()
        self._build_image_settings_panel()

        # -------------------------------------------------------------
        # 5. FOOTER & PROGRESS CONTROLS
        # -------------------------------------------------------------
        footer_frame = ctk.CTkFrame(
            self,
            corner_radius=8,
            fg_color=THEME_HEADER,
            border_width=1,
            border_color=THEME_BORDER
        )
        footer_frame.grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 14))
        footer_frame.grid_columnconfigure(0, weight=1)

        f_top = ctk.CTkFrame(footer_frame, fg_color="transparent")
        f_top.grid(row=0, column=0, sticky="ew", padx=16, pady=(10, 4))
        f_top.grid_columnconfigure(1, weight=1)

        self.lbl_status = ctk.CTkLabel(
            f_top,
            text="Siap untuk konversi.",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12, weight="bold"),
            text_color=TEXT_SECONDARY,
            anchor="w"
        )
        self.lbl_status.grid(row=0, column=0, sticky="w")

        self.lbl_savings_summary = ctk.CTkLabel(
            f_top,
            text="",
            font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"),
            text_color=ACCENT_GREEN,
            anchor="e"
        )
        self.lbl_savings_summary.grid(row=0, column=2, sticky="e")

        # Progress bar
        self.progress_file = ctk.CTkProgressBar(
            footer_frame,
            height=8,
            fg_color="#161a26",
            progress_color=ACCENT_PRIMARY
        )
        self.progress_file.grid(row=1, column=0, sticky="ew", padx=16, pady=(2, 6))
        self.progress_file.set(0.0)

        # Action buttons
        btn_bar = ctk.CTkFrame(footer_frame, fg_color="transparent")
        btn_bar.grid(row=2, column=0, sticky="ew", padx=16, pady=(4, 10))
        btn_bar.grid_columnconfigure(0, weight=1)

        self.btn_open_folder = ctk.CTkButton(
            btn_bar,
            text="📁  Buka Folder Hasil",
            command=self._action_open_output_folder,
            fg_color="#181d2a",
            hover_color="#242b3d",
            text_color="#cbd5e1",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12),
            width=165,
            height=34,
            corner_radius=6,
            state="disabled"
        )
        self.btn_open_folder.pack(side="left")

        self.btn_cancel = ctk.CTkButton(
            btn_bar,
            text="⏹  Batal",
            command=self._action_cancel,
            fg_color="#7f1d1d",
            hover_color="#991b1b",
            text_color="#fca5a5",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12, weight="bold"),
            width=100,
            height=34,
            corner_radius=6,
            state="disabled"
        )
        self.btn_cancel.pack(side="right", padx=(10, 0))

        self.btn_start = ctk.CTkButton(
            btn_bar,
            text="▶  Mulai Konversi ke MP4",
            command=self._action_start_conversion,
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=13, weight="bold"),
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_HOVER,
            text_color="#ffffff",
            width=230,
            height=36,
            corner_radius=6
        )
        self.btn_start.pack(side="right")

    # -------------------------------------------------------------
    # SETTINGS PANELS (VIDEO, AUDIO, IMAGE) - Symmetrical 2x3 Grid
    # -------------------------------------------------------------
    def _build_video_settings_panel(self):
        """Video configuration with 2x3 symmetrical alignment."""
        self.video_panel = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        self.video_panel.grid_columnconfigure((0, 1, 2), weight=1, uniform="vcols")
        self.video_panel.grid_rowconfigure((0, 1), weight=1)

        # ROW 0
        c00 = ctk.CTkFrame(self.video_panel, fg_color="transparent")
        c00.grid(row=0, column=0, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c00, text="📐  Resolusi Video:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_video_res = ctk.CTkComboBox(
            c00,
            values=["1080p", "720p", "4K", "Original"],
            width=270,
            command=self._on_video_resolution_changed,
            **COMBOBOX_STYLE
        )
        self.cmb_video_res.pack(fill="x", pady=(4, 0))
        self.cmb_video_res.set("1080p")

        c01 = ctk.CTkFrame(self.video_panel, fg_color="transparent")
        c01.grid(row=0, column=1, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c01, text="🎞️  Framerate (FPS):", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_video_fps = ctk.CTkComboBox(
            c01,
            values=VIDEO_FPS_OPTIONS,
            width=270,
            **COMBOBOX_STYLE
        )
        self.cmb_video_fps.pack(fill="x", pady=(4, 0))
        self.cmb_video_fps.set(VIDEO_FPS_OPTIONS[0])

        c02 = ctk.CTkFrame(self.video_panel, fg_color="transparent")
        c02.grid(row=0, column=2, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c02, text="⚡  Video Codec:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_video_codec = ctk.CTkComboBox(
            c02,
            values=list(VIDEO_CODECS.keys()),
            width=270,
            **COMBOBOX_STYLE
        )
        self.cmb_video_codec.pack(fill="x", pady=(4, 0))
        self.cmb_video_codec.set("H.264 (Universal MP4)")

        # ROW 1
        c10 = ctk.CTkFrame(self.video_panel, fg_color="transparent")
        c10.grid(row=1, column=0, padx=14, pady=(6, 12), sticky="nsew")
        ctk.CTkLabel(c10, text="🎯  Video Bitrate:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_video_bitrate = ctk.CTkComboBox(
            c10,
            values=VIDEO_RESOLUTIONS["1080p"]["bitrates"],
            width=270,
            **COMBOBOX_STYLE
        )
        self.cmb_video_bitrate.pack(fill="x", pady=(4, 0))
        self.cmb_video_bitrate.set(VIDEO_RESOLUTIONS["1080p"]["default_bitrate"])

        c11 = ctk.CTkFrame(self.video_panel, fg_color="transparent")
        c11.grid(row=1, column=1, padx=14, pady=(6, 12), sticky="nsew")
        ctk.CTkLabel(c11, text="🏷️  Penamaan File (Opsional):", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.entry_custom_name = ctk.CTkEntry(
            c11,
            placeholder_text="Contoh: stream (-> stream_1, stream_2...)",
            width=270,
            **ENTRY_STYLE
        )
        self.entry_custom_name.pack(fill="x", pady=(4, 0))

        c12 = ctk.CTkFrame(self.video_panel, fg_color="transparent")
        c12.grid(row=1, column=2, padx=14, pady=(6, 12), sticky="nsew")
        self._build_destination_control(c12, panel_type="video")

    def _build_audio_settings_panel(self):
        """Audio configuration with 2x3 symmetrical alignment."""
        self.audio_panel = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        self.audio_panel.grid_columnconfigure((0, 1, 2), weight=1, uniform="acols")
        self.audio_panel.grid_rowconfigure((0, 1), weight=1)

        # ROW 0
        c00 = ctk.CTkFrame(self.audio_panel, fg_color="transparent")
        c00.grid(row=0, column=0, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c00, text="🎯  Profil Preset:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.audio_preset_names = [p["name"] for p in AUDIO_PRESETS.values()] + ["⚙️ Kustom / Manual"]
        self.cmb_audio_preset = ctk.CTkComboBox(
            c00,
            values=self.audio_preset_names,
            width=270,
            command=self._on_audio_preset_changed,
            **COMBOBOX_STYLE
        )
        self.cmb_audio_preset.pack(fill="x", pady=(4, 0))

        c01 = ctk.CTkFrame(self.audio_panel, fg_color="transparent")
        c01.grid(row=0, column=1, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c01, text="⚡  Kualitas / Bitrate MP3:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_audio_bitrate = ctk.CTkComboBox(
            c01,
            values=["64k (Sangat Kecil)", "96k (Podcast/Voice)", "128k (Standar Rekomendasi)", "160k", "192k (Musik Jernih)", "256k", "320k (Studio Maksimal)"],
            width=270,
            command=self._on_audio_custom_changed,
            **COMBOBOX_STYLE
        )
        self.cmb_audio_bitrate.pack(fill="x", pady=(4, 0))

        c02 = ctk.CTkFrame(self.audio_panel, fg_color="transparent")
        c02.grid(row=0, column=2, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c02, text="🎚️  Saluran Audio:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_channel = ctk.CTkComboBox(
            c02,
            values=["Stereo", "Mono (Hemat Ukuran 50%)", "Pertahankan Asli"],
            width=270,
            command=self._on_audio_custom_changed,
            **COMBOBOX_STYLE
        )
        self.cmb_channel.pack(fill="x", pady=(4, 0))

        # ROW 1
        c10 = ctk.CTkFrame(self.audio_panel, fg_color="transparent")
        c10.grid(row=1, column=0, padx=14, pady=(6, 12), sticky="nsew")
        ctk.CTkLabel(c10, text="✨  Peningkatan Suara:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.sw_clarity = ctk.CTkSwitch(
            c10,
            text="Kejernihan Vokal (Clarity EQ)",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12),
            text_color=TEXT_PRIMARY,
            progress_color=ACCENT_PRIMARY,
            command=self._on_audio_custom_changed
        )
        self.sw_clarity.pack(anchor="w", pady=(8, 0))

        c11 = ctk.CTkFrame(self.audio_panel, fg_color="transparent")
        c11.grid(row=1, column=1, padx=14, pady=(6, 12), sticky="nsew")
        ctk.CTkLabel(c11, text="🔊  Standar Volume:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.sw_normalize = ctk.CTkSwitch(
            c11,
            text="Normalisasi Volume (EBU R128)",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12),
            text_color=TEXT_PRIMARY,
            progress_color=ACCENT_PRIMARY,
            command=self._on_audio_custom_changed
        )
        self.sw_normalize.pack(anchor="w", pady=(8, 0))

        c12 = ctk.CTkFrame(self.audio_panel, fg_color="transparent")
        c12.grid(row=1, column=2, padx=14, pady=(6, 12), sticky="nsew")
        self._build_destination_control(c12, panel_type="audio")

    def _build_image_settings_panel(self):
        """Image configuration matching YouTube thumbnail <2MB requirement with 2x3 symmetrical alignment."""
        self.image_panel = ctk.CTkFrame(self.settings_frame, fg_color="transparent")
        self.image_panel.grid_columnconfigure((0, 1, 2), weight=1, uniform="icols")
        self.image_panel.grid_rowconfigure((0, 1), weight=1)

        # ROW 0
        c00 = ctk.CTkFrame(self.image_panel, fg_color="transparent")
        c00.grid(row=0, column=0, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c00, text="🎯  Target Ukuran File:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_img_target_size = ctk.CTkComboBox(
            c00,
            values=list(IMAGE_TARGET_SIZES.keys()),
            width=270,
            **COMBOBOX_STYLE
        )
        self.cmb_img_target_size.pack(fill="x", pady=(4, 0))
        self.cmb_img_target_size.set("Maks 2 MB (YouTube Thumbnail)")

        c01 = ctk.CTkFrame(self.image_panel, fg_color="transparent")
        c01.grid(row=0, column=1, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c01, text="📐  Resolusi / Dimensi:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_img_res = ctk.CTkComboBox(
            c01,
            values=list(IMAGE_RESOLUTIONS.keys()),
            width=270,
            **COMBOBOX_STYLE
        )
        self.cmb_img_res.pack(fill="x", pady=(4, 0))
        self.cmb_img_res.set("Original (Pertahankan Dimensi Asli)")

        c02 = ctk.CTkFrame(self.image_panel, fg_color="transparent")
        c02.grid(row=0, column=2, padx=14, pady=(10, 6), sticky="nsew")
        ctk.CTkLabel(c02, text="🎨  Format Output:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_img_fmt = ctk.CTkComboBox(
            c02,
            values=list(IMAGE_FORMATS.keys()),
            width=270,
            **COMBOBOX_STYLE
        )
        self.cmb_img_fmt.pack(fill="x", pady=(4, 0))
        self.cmb_img_fmt.set("JPG (Paling Kompatibel - Rekomendasi)")

        # ROW 1
        c10 = ctk.CTkFrame(self.image_panel, fg_color="transparent")
        c10.grid(row=1, column=0, padx=14, pady=(6, 12), sticky="nsew")
        ctk.CTkLabel(c10, text="⚡  Ketajaman Visual:", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.cmb_img_quality = ctk.CTkComboBox(
            c10,
            values=list(IMAGE_QUALITY_PRESETS.keys()),
            width=270,
            **COMBOBOX_STYLE
        )
        self.cmb_img_quality.pack(fill="x", pady=(4, 0))
        self.cmb_img_quality.set("Tinggi / Tajam (92% - Rekomendasi)")

        c11 = ctk.CTkFrame(self.image_panel, fg_color="transparent")
        c11.grid(row=1, column=1, padx=14, pady=(6, 12), sticky="nsew")
        ctk.CTkLabel(c11, text="🏷️  Penamaan File (Opsional):", font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w")
        self.entry_custom_name_img = ctk.CTkEntry(
            c11,
            placeholder_text="Contoh: thumb (-> thumb_1, thumb_2...)",
            width=270,
            **ENTRY_STYLE
        )
        self.entry_custom_name_img.pack(fill="x", pady=(4, 0))

        c12 = ctk.CTkFrame(self.image_panel, fg_color="transparent")
        c12.grid(row=1, column=2, padx=14, pady=(6, 12), sticky="nsew")
        self._build_destination_control(c12, panel_type="image")

    def _build_destination_control(self, parent_frame, panel_type: str = "video"):
        """Unified destination control: auto 'output' subfolder default with optional custom folder."""
        box = ctk.CTkFrame(parent_frame, fg_color="transparent")
        box.pack(fill="both", expand=True)

        ctk.CTkLabel(
            box,
            text="📂  Folder Tujuan (Output):",
            font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=12, weight="bold"),
            text_color=TEXT_PRIMARY
        ).pack(anchor="w")

        # Auto subfolder checkbox (checked by default)
        chk_auto = ctk.CTkCheckBox(
            box,
            text="Simpan ke subfolder 'output' otomatis",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=11, weight="bold"),
            text_color=TEXT_PRIMARY,
            fg_color=ACCENT_PRIMARY,
            hover_color=ACCENT_HOVER,
            corner_radius=4,
            command=self._on_auto_output_toggled
        )
        chk_auto.pack(anchor="w", pady=(4, 3))
        chk_auto.select()

        # Path display and browse button in one row
        path_box = ctk.CTkFrame(box, fg_color="transparent")
        path_box.pack(fill="x", pady=(2, 0))

        lbl_path = ctk.CTkLabel(
            path_box,
            text="[Otomatis: <Folder Asal>\\output\\]",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=11),
            text_color=ACCENT_CYAN,
            anchor="w"
        )
        lbl_path.pack(side="left", fill="x", expand=True, padx=(0, 6))

        btn_browse = ctk.CTkButton(
            path_box,
            text="Pilih...",
            width=62,
            height=26,
            fg_color="#1a202e",
            hover_color="#273046",
            text_color="#94a3b8",
            corner_radius=5,
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=11),
            command=self._action_select_custom_output_dir
        )
        btn_browse.pack(side="right")

        if panel_type == "video":
            self.chk_auto_video = chk_auto
            self.lbl_path_video = lbl_path
            self.btn_browse_video = btn_browse
        elif panel_type == "audio":
            self.chk_auto_audio = chk_auto
            self.lbl_path_audio = lbl_path
            self.btn_browse_audio = btn_browse
        elif panel_type == "image":
            self.chk_auto_image = chk_auto
            self.lbl_path_image = lbl_path
            self.btn_browse_image = btn_browse

    def _sync_destination_ui(self):
        """Synchronizes destination controls across video, audio, and image tabs."""
        is_auto = self.auto_output_subfolder
        custom = self.custom_output_dir

        for chk in (getattr(self, "chk_auto_video", None), getattr(self, "chk_auto_audio", None), getattr(self, "chk_auto_image", None)):
            if chk:
                if is_auto:
                    chk.select()
                else:
                    chk.deselect()

        if is_auto or not custom:
            disp_text = "[Otomatis: <Folder Asal>\\output\\]"
            disp_color = ACCENT_CYAN
        else:
            p = Path(custom)
            disp_text = str(p) if len(str(p)) <= 28 else (str(p)[:12] + "..." + str(p)[-13:])
            disp_color = TEXT_PRIMARY

        for lbl in (getattr(self, "lbl_path_video", None), getattr(self, "lbl_path_audio", None), getattr(self, "lbl_path_image", None)):
            if lbl:
                lbl.configure(text=disp_text, text_color=disp_color)

    def _on_auto_output_toggled(self):
        """Handles user clicking the auto subfolder checkbox."""
        if self.current_mode == "video":
            chk = getattr(self, "chk_auto_video", None)
        elif self.current_mode == "image":
            chk = getattr(self, "chk_auto_image", None)
        else:
            chk = getattr(self, "chk_auto_audio", None)

        if chk and chk.get() == 1:
            self.auto_output_subfolder = True
            self.custom_output_dir = None
        else:
            self.auto_output_subfolder = False
            if not self.custom_output_dir:
                self._action_select_custom_output_dir()
        self._sync_destination_ui()

    def _action_select_custom_output_dir(self):
        folder = filedialog.askdirectory(title="Pilih Folder Output Khusus")
        if folder:
            self.custom_output_dir = folder
            self.auto_output_subfolder = False
        self._sync_destination_ui()

    # -------------------------------------------------------------
    # PANEL SWITCHING & MODES
    # -------------------------------------------------------------
    def _show_video_panel(self):
        self.audio_panel.grid_forget()
        self.image_panel.grid_forget()
        self.video_panel.grid(row=0, column=0, sticky="nsew")
        self.lbl_mode_badge.configure(text="Mode: Video MP4", text_color=ACCENT_GREEN, fg_color="#122324")
        self.btn_start.configure(text="▶  Mulai Konversi ke MP4")
        self.lbl_hdr_result.configure(text="Ukuran MP4")
        self._sync_destination_ui()

    def _show_audio_panel(self):
        self.video_panel.grid_forget()
        self.image_panel.grid_forget()
        self.audio_panel.grid(row=0, column=0, sticky="nsew")
        self.lbl_mode_badge.configure(text="Mode: Audio MP3", text_color=ACCENT_CYAN, fg_color="#172033")
        self.btn_start.configure(text="▶  Mulai Konversi ke MP3")
        self.lbl_hdr_result.configure(text="Ukuran MP3")
        self._sync_destination_ui()

    def _show_image_panel(self):
        self.video_panel.grid_forget()
        self.audio_panel.grid_forget()
        self.image_panel.grid(row=0, column=0, sticky="nsew")
        self.lbl_mode_badge.configure(text="Mode: Kompres Gambar", text_color="#38bdf8", fg_color="#172033")
        self.btn_start.configure(text="▶  Mulai Kompres Gambar")
        self.lbl_hdr_result.configure(text="Ukuran Hasil")
        self._sync_destination_ui()

    def _on_mode_changed(self, value: str):
        if "Video" in value:
            self.current_mode = "video"
            self._show_video_panel()
        elif "Gambar" in value or "Image" in value:
            self.current_mode = "image"
            self._show_image_panel()
        elif "Ekstrak" in value:
            self.current_mode = "extract"
            self._show_audio_panel()
            self.lbl_mode_badge.configure(text="Mode: Ekstrak MP3", text_color=ACCENT_AMBER, fg_color="#261c10")
            self.btn_start.configure(text="▶  Ekstrak Audio ke MP3")
            self.lbl_hdr_result.configure(text="Ukuran MP3")
        else:
            self.current_mode = "audio"
            self._show_audio_panel()

    def _on_video_resolution_changed(self, choice: str):
        """Updates the Video Bitrate dropdown dynamically based on selected Resolution."""
        cfg = VIDEO_RESOLUTIONS.get(choice, VIDEO_RESOLUTIONS["Original"])
        self.cmb_video_bitrate.configure(values=cfg["bitrates"])
        self.cmb_video_bitrate.set(cfg["default_bitrate"])

    def _setup_dnd(self):
        if HAS_DND:
            try:
                self.drop_target_register(DND_FILES)
                self.dnd_bind("<<Drop>>", self._on_drop)
            except Exception as e:
                print(f"[!] DnD init warning: {e}")

    def _on_drop(self, event):
        if self.is_converting:
            return
        data = event.data
        if not data:
            return
        raw_paths = re.findall(r'\{([^}]+)\}|(\S+)', data)
        paths = []
        for g1, g2 in raw_paths:
            p_str = g1 if g1 else g2
            paths.append(Path(p_str))
        self._add_paths_to_queue(paths)

    def _apply_audio_preset(self, key: str):
        if key in AUDIO_PRESETS:
            p = AUDIO_PRESETS[key]
            self.cmb_audio_preset.set(p["name"])
            br = p["bitrate"]
            for val in self.cmb_audio_bitrate._values:
                if val.startswith(br):
                    self.cmb_audio_bitrate.set(val)
                    break
            if p["channels"] == 1:
                self.cmb_channel.set("Mono (Hemat Ukuran 50%)")
            elif p["channels"] == 2:
                self.cmb_channel.set("Stereo")
            else:
                self.cmb_channel.set("Pertahankan Asli")

            if p["clarity_eq"]:
                self.sw_clarity.select()
            else:
                self.sw_clarity.deselect()

            if p["normalize"]:
                self.sw_normalize.select()
            else:
                self.sw_normalize.deselect()

    def _on_audio_preset_changed(self, choice: str):
        for key, p in AUDIO_PRESETS.items():
            if p["name"] == choice:
                self._apply_audio_preset(key)
                return

    def _on_audio_custom_changed(self, *args):
        curr = self.cmb_audio_preset.get()
        if not curr.startswith("⚙️"):
            self.cmb_audio_preset.set("⚙️ Kustom / Manual")

    # -------------------------------------------------------------
    # QUEUE & FILE MANAGEMENT
    # -------------------------------------------------------------
    def _action_add_files(self):
        if self.is_converting:
            return

        if self.current_mode == "image":
            filetypes = [
                ("Image Files (*.jpg, *.png, *.webp, *.jpeg...)", "*.jpg *.jpeg *.png *.webp *.bmp *.tiff *.tif"),
                ("Semua File Media", "*.*")
            ]
        elif self.current_mode == "video":
            filetypes = [
                ("Video Files (*.mp4, *.webm, *.mkv, *.mov, *.hevc...)", "*.mp4 *.webm *.mkv *.mov *.avi *.ts *.m4v *.flv *.wmv *.hevc *.h265"),
                ("Image Files (*.jpg, *.png, *.webp...)", "*.jpg *.jpeg *.png *.webp"),
                ("Audio Files (*.wav, *.aac, *.mp3, *.flac...)", "*.wav *.aac *.m4a *.flac *.ogg *.wma *.opus *.mp3"),
                ("Semua File Media", "*.*")
            ]
        else:
            filetypes = [
                ("Audio Files (*.wav, *.aac, *.mp3, *.flac...)", "*.wav *.aac *.m4a *.flac *.ogg *.wma *.opus *.mp3"),
                ("Video Files (*.mp4, *.webm, *.mkv, *.mov, *.hevc...)", "*.mp4 *.webm *.mkv *.mov *.avi *.ts *.m4v *.flv *.wmv *.hevc *.h265"),
                ("Image Files (*.jpg, *.png, *.webp...)", "*.jpg *.jpeg *.png *.webp"),
                ("Semua File Media", "*.*")
            ]

        files = filedialog.askopenfilenames(
            title="Pilih File Media",
            filetypes=filetypes
        )
        if files:
            self._add_paths_to_queue([Path(f) for f in files])

    def _action_add_folder(self):
        if self.is_converting:
            return
        folder = filedialog.askdirectory(title="Pilih Folder Berisi File Media")
        if not folder:
            return
        p = Path(folder)
        all_files = []
        for ext in SUPPORTED_EXTENSIONS:
            all_files.extend(list(p.rglob(f"*{ext}")))
            all_files.extend(list(p.rglob(f"*{ext.upper()}")))
        unique_paths = sorted(list(set(all_files)))
        self._add_paths_to_queue(unique_paths)

    def _add_paths_to_queue(self, paths: List[Path]):
        existing = {item["path"] for item in self.file_queue}
        added = 0
        for p in paths:
            if not p.is_file():
                continue
            ext = p.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue
            if p in existing:
                continue
            self._create_queue_row(p)
            existing.add(p)
            added += 1

        if added > 0:
            self.empty_frame.pack_forget()
            self._update_queue_ui_stats()
            self.lbl_status.configure(
                text=f"{len(self.file_queue)} file siap dikonversi.",
                text_color=TEXT_PRIMARY
            )

    def _create_queue_row(self, path: Path):
        file_size = path.stat().st_size
        idx = len(self.file_queue)

        row_bg = THEME_ROW if idx % 2 == 0 else THEME_ROW_ALT
        row_frame = ctk.CTkFrame(
            self.scroll_list,
            fg_color=row_bg,
            corner_radius=6,
            height=38
        )
        row_frame.pack(fill="x", pady=2)
        row_frame.grid_columnconfigure(0, weight=1)
        row_frame.grid_columnconfigure(1, weight=0, minsize=110)
        row_frame.grid_columnconfigure(2, weight=0, minsize=120)
        row_frame.grid_columnconfigure(3, weight=0, minsize=110)
        row_frame.grid_columnconfigure(4, weight=0, minsize=90)
        row_frame.grid_columnconfigure(5, weight=0, minsize=50)

        name_str = path.name
        if len(name_str) > 42:
            name_str = name_str[:24] + "..." + name_str[-15:]

        lbl_name = ctk.CTkLabel(
            row_frame,
            text=name_str,
            anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12),
            text_color=TEXT_PRIMARY
        )
        lbl_name.grid(row=0, column=0, sticky="ew", padx=(12, 0), pady=4)

        lbl_orig = ctk.CTkLabel(
            row_frame,
            text=format_bytes(file_size),
            width=110,
            anchor="center",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=11),
            text_color=TEXT_SECONDARY
        )
        lbl_orig.grid(row=0, column=1, pady=4)

        lbl_status = ctk.CTkLabel(
            row_frame,
            text="⏳ Siap",
            width=120,
            anchor="center",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=11),
            text_color=TEXT_SECONDARY
        )
        lbl_status.grid(row=0, column=2, pady=4)

        lbl_new_size = ctk.CTkLabel(
            row_frame,
            text="-",
            width=110,
            anchor="center",
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=11),
            text_color=TEXT_SECONDARY
        )
        lbl_new_size.grid(row=0, column=3, pady=4)

        lbl_savings = ctk.CTkLabel(
            row_frame,
            text="-",
            width=90,
            anchor="center",
            font=ctk.CTkFont(family=FONT_FAMILY_TITLE, size=11, weight="bold"),
            text_color=ACCENT_GREEN
        )
        lbl_savings.grid(row=0, column=4, pady=4)

        btn_del = ctk.CTkButton(
            row_frame,
            text="✕",
            width=28,
            height=24,
            fg_color="transparent",
            hover_color="#2d3144",
            text_color=ACCENT_RED,
            font=ctk.CTkFont(family=FONT_FAMILY_BODY, size=12, weight="bold"),
            command=lambda p=path: self._action_remove_item(p)
        )
        btn_del.grid(row=0, column=5, padx=11, pady=4)

        item = {
            "path": path,
            "size": file_size,
            "status": "ready",
            "row_frame": row_frame,
            "lbl_status": lbl_status,
            "lbl_new_size": lbl_new_size,
            "lbl_savings": lbl_savings,
            "btn_del": btn_del,
            "result": None
        }
        self.file_queue.append(item)

    def _action_remove_item(self, path: Path):
        if self.is_converting:
            return
        idx = next((i for i, item in enumerate(self.file_queue) if item["path"] == path), None)
        if idx is not None:
            item = self.file_queue.pop(idx)
            item["row_frame"].destroy()
            self._update_queue_ui_stats()
            if not self.file_queue:
                self.empty_frame.pack(expand=True, fill="both", pady=65)

    def _action_clear_all(self):
        if self.is_converting:
            return
        for item in self.file_queue:
            item["row_frame"].destroy()
        self.file_queue.clear()
        self._update_queue_ui_stats()
        self.empty_frame.pack(expand=True, fill="both", pady=65)
        self.lbl_savings_summary.configure(text="")
        self.progress_file.set(0.0)
        self.lbl_status.configure(text="Siap untuk konversi.", text_color=TEXT_SECONDARY)

    def _update_queue_ui_stats(self):
        total_files = len(self.file_queue)
        total_size = sum(item["size"] for item in self.file_queue)
        self.lbl_queue_count.configure(
            text=f"Antrean: {total_files} file ({format_bytes(total_size)})" if total_files > 0 else "Antrean: 0 file (0 B)"
        )

    # -------------------------------------------------------------
    # CONVERSION ORCHESTRATION & WORKER
    # -------------------------------------------------------------
    def _action_start_conversion(self):
        if not self.file_queue:
            messagebox.showwarning("Peringatan", "Daftar antrean kosong. Silakan tambahkan file terlebih dahulu.")
            return

        if self.is_converting:
            return

        self.is_converting = True
        self.cancel_requested = False

        self.btn_start.configure(state="disabled", fg_color=ACCENT_HOVER)
        self.btn_cancel.configure(state="normal")
        self.btn_add_files.configure(state="disabled")
        self.btn_add_folder.configure(state="disabled")
        self.btn_clear_all.configure(state="disabled")
        self.btn_open_folder.configure(state="disabled")
        self.mode_switcher.configure(state="disabled")

        threading.Thread(target=self._conversion_worker, daemon=True).start()

    def _action_cancel(self):
        if self.is_converting:
            self.cancel_requested = True
            self.lbl_status.configure(text="Membatalkan proses konversi...", text_color=ACCENT_AMBER)
            self.converter.cancel()

    def _action_open_output_folder(self):
        target = self.last_output_dir or self.custom_output_dir
        if not target and self.file_queue:
            target = str(self.file_queue[0]["path"].parent / "output")
        if target and os.path.exists(target):
            try:
                os.startfile(target)
            except Exception as e:
                messagebox.showerror("Error", f"Gagal membuka folder:\n{e}")
        else:
            messagebox.showinfo("Informasi", "Folder output belum tersedia.")

    def _conversion_worker(self):
        mode = self.current_mode
        total_items = len(self.file_queue)
        total_orig_bytes = 0
        total_new_bytes = 0
        success_count = 0

        # Read configuration values
        audio_br = self.cmb_audio_bitrate.get().split()[0]
        audio_ch = 1 if "Mono" in self.cmb_channel.get() else 2 if "Stereo" in self.cmb_channel.get() else None
        clarity_eq = bool(self.sw_clarity.get())
        normalize = bool(self.sw_normalize.get())

        video_res = self.cmb_video_res.get()
        video_br = self.cmb_video_bitrate.get()
        video_fps = self.cmb_video_fps.get()
        video_codec = self.cmb_video_codec.get()
        custom_name_video = self.entry_custom_name.get().strip()

        img_target_size = self.cmb_img_target_size.get()
        img_res = self.cmb_img_res.get()
        img_fmt = self.cmb_img_fmt.get()
        img_quality = self.cmb_img_quality.get()
        custom_name_img = self.entry_custom_name_img.get().strip()

        for idx, item in enumerate(self.file_queue, 1):
            if self.cancel_requested:
                break

            in_p = item["path"]
            total_orig_bytes += item["size"]

            # Calculate destination folder & path
            if not self.auto_output_subfolder and self.custom_output_dir:
                dest_dir = Path(self.custom_output_dir)
                dest_dir.mkdir(parents=True, exist_ok=True)
                out_dir_for_resolve = dest_dir
                auto_sub = False
            else:
                dest_dir = in_p.parent / "output"
                dest_dir.mkdir(parents=True, exist_ok=True)
                out_dir_for_resolve = None
                auto_sub = True

            self.last_output_dir = str(dest_dir)

            if mode == "video":
                out_p = resolve_output_path(
                    input_path=in_p,
                    output_dir=out_dir_for_resolve,
                    custom_name=custom_name_video,
                    index=idx,
                    target_ext=".mp4",
                    auto_subfolder=auto_sub
                )
            elif mode == "image":
                target_ext = ".jpg"
                for k, ext in IMAGE_FORMATS.items():
                    if k == img_fmt:
                        target_ext = ext if ext != "same" else in_p.suffix.lower()
                        break
                if target_ext in (".jpeg", ".jpg"):
                    target_ext = ".jpg"

                out_p = resolve_output_path(
                    input_path=in_p,
                    output_dir=out_dir_for_resolve,
                    custom_name=custom_name_img,
                    index=idx,
                    target_ext=target_ext,
                    auto_subfolder=auto_sub
                )
            else:
                out_p = resolve_output_path(
                    input_path=in_p,
                    output_dir=out_dir_for_resolve,
                    custom_name=custom_name_video if custom_name_video else "",
                    index=idx,
                    target_ext=".mp3",
                    auto_subfolder=auto_sub
                )

            def update_item_start(i=item, current=idx):
                i["lbl_status"].configure(text="🔄 Proses...", text_color=ACCENT_CYAN)
                self.lbl_status.configure(
                    text=f"Memproses [{current}/{total_items}]: {i['path'].name}",
                    text_color=ACCENT_CYAN
                )
                self.progress_file.set(0.0)
            self.after(0, update_item_start)

            def on_progress(pct: float, msg: str):
                self.after(0, lambda: self.progress_file.set(pct / 100.0))

            try:
                if mode == "video":
                    res = self.converter.convert_video(
                        input_path=str(in_p),
                        output_path=str(out_p),
                        resolution=video_res,
                        bitrate_preset=video_br,
                        fps=video_fps,
                        codec=video_codec,
                        progress_callback=on_progress
                    )
                elif mode == "image":
                    res = self.converter.compress_image(
                        input_path=str(in_p),
                        output_path=str(out_p),
                        target_size_preset=img_target_size,
                        resolution_preset=img_res,
                        format_preset=img_fmt,
                        quality_preset=img_quality,
                        progress_callback=on_progress
                    )
                else:
                    res = self.converter.convert_audio(
                        input_path=str(in_p),
                        output_path=str(out_p),
                        bitrate=audio_br,
                        channels=audio_ch,
                        sample_rate=44100,
                        clarity_eq=clarity_eq,
                        normalize=normalize,
                        progress_callback=on_progress
                    )

                item["result"] = res
                total_new_bytes += res["new_size"]
                success_count += 1

                def update_item_success(i=item, r=res):
                    i["lbl_status"].configure(text="✔ Selesai", text_color=ACCENT_GREEN)
                    i["lbl_new_size"].configure(text=r["new_size_formatted"], text_color=TEXT_PRIMARY)
                    pct_str = f"-{r['savings_percent']}%" if r['savings_percent'] > 0 else f"+{abs(r['savings_percent'])}%"
                    i["lbl_savings"].configure(text=pct_str, text_color=ACCENT_GREEN)
                self.after(0, update_item_success)

            except InterruptedError:
                def update_item_cancel(i=item):
                    i["lbl_status"].configure(text="⏹ Batal", text_color=ACCENT_AMBER)
                self.after(0, update_item_cancel)
                break
            except Exception as e:
                def update_item_fail(i=item, err=str(e)):
                    i["lbl_status"].configure(text="❌ Gagal", text_color=ACCENT_RED)
                    print(f"Error processing {i['path']}: {err}")
                self.after(0, update_item_fail)

        def finish_ui():
            self.is_converting = False
            self.progress_file.set(1.0 if success_count > 0 else 0.0)

            self.btn_start.configure(state="normal", fg_color=ACCENT_PRIMARY)
            self.btn_cancel.configure(state="disabled")
            self.btn_add_files.configure(state="normal")
            self.btn_add_folder.configure(state="normal")
            self.btn_clear_all.configure(state="normal")
            self.mode_switcher.configure(state="normal")

            if success_count > 0:
                self.btn_open_folder.configure(state="normal")

            if self.cancel_requested:
                self.lbl_status.configure(text=f"Dibatalkan. Berhasil: {success_count}/{total_items} file.", text_color=ACCENT_AMBER)
            elif success_count == total_items:
                saved = max(0, total_orig_bytes - total_new_bytes)
                saved_pct = round((saved / total_orig_bytes) * 100, 1) if total_orig_bytes > 0 else 0
                self.lbl_status.configure(text=f"✔ Semua {success_count} file berhasil diproses!", text_color=ACCENT_GREEN)
                if saved > 0:
                    self.lbl_savings_summary.configure(text=f"Total Hemat: {format_bytes(saved)} (-{saved_pct}%)")
                else:
                    self.lbl_savings_summary.configure(text=f"Total Ukuran: {format_bytes(total_new_bytes)}")
            else:
                self.lbl_status.configure(
                    text=f"Selesai dengan catatan: {success_count} sukses, {total_items - success_count} gagal.",
                    text_color=ACCENT_AMBER
                )

        self.after(0, finish_ui)


def main():
    app = MediaConverterApp()
    app.mainloop()

if __name__ == "__main__":
    main()

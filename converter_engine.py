"""
CYS MediaConverter - Core Engine
Handles Audio & Video conversion:
- Audio: WAV, AAC, M4A, FLAC, OGG, WMA, OPUS -> MP3 with clarity EQ & loudness normalization.
- Video: WebM, MP4, MKV, MOV, HEVC, H.265, AVI -> MP4 (H.264 / H.265) with custom resolution (720p, 1080p, 4K),
  bitrate presets, framerate (30/60 FPS), and custom output numbering.
"""

import os
import re
import sys
import time
import subprocess
from pathlib import Path
from typing import Optional, Callable, Dict, Any, List

# Supported formats
AUDIO_EXTENSIONS = {
    ".wav", ".aac", ".m4a", ".flac", ".ogg", ".wma", ".opus", 
    ".aiff", ".aif", ".amr", ".mp3", ".mp2", ".ac3", ".ape", ".wv"
}

VIDEO_EXTENSIONS = {
    ".mp4", ".mkv", ".webm", ".avi", ".mov", ".flv", ".wmv", ".m4v",
    ".hevc", ".h265", ".ts", ".m2ts", ".3gp", ".vob", ".ogv"
}

IMAGE_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif"
}

SUPPORTED_EXTENSIONS = AUDIO_EXTENSIONS.union(VIDEO_EXTENSIONS).union(IMAGE_EXTENSIONS)

# -------------------------------------------------------------
# AUDIO PRESETS
# -------------------------------------------------------------
AUDIO_PRESETS = {
    "music_balanced": {
        "name": "🎵 Musik Seimbang (Hemat & Jernih)",
        "description": "128 kbps, Stereo, Kualitas Standar Universal (~1MB/menit)",
        "bitrate": "128k",
        "channels": 2,
        "clarity_eq": False,
        "normalize": False,
        "sample_rate": 44100
    },
    "voice_clear": {
        "name": "🎙️ Rekaman Suara / Voice Note (Kecil & Jelas)",
        "description": "96 kbps, Mono, Filter Kejernihan Vokal + Normalisasi Volume",
        "bitrate": "96k",
        "channels": 1,  # Mono
        "clarity_eq": True,
        "normalize": True,
        "sample_rate": 44100
    },
    "voice_balanced": {
        "name": "🎙️ Podcast / Presentasi Suara (Standar)",
        "description": "128 kbps, Stereo, Filter Kejernihan + Normalisasi",
        "bitrate": "128k",
        "channels": 2,
        "clarity_eq": True,
        "normalize": True,
        "sample_rate": 44100
    },
    "music_high": {
        "name": "🎧 Musik Kualitas Tinggi",
        "description": "192 kbps, Stereo, Detail Audio Akurat & Bening",
        "bitrate": "192k",
        "channels": 2,
        "clarity_eq": False,
        "normalize": False,
        "sample_rate": 44100
    },
    "ultra_compact": {
        "name": "📦 Ukuran Super Hemat (Kompresi Maksimal)",
        "description": "64 kbps, Mono, Sangat Ringan untuk Dokumen/Arsip",
        "bitrate": "64k",
        "channels": 1,
        "clarity_eq": True,
        "normalize": True,
        "sample_rate": 44100
    },
    "studio_max": {
        "name": "💎 Kualitas Studio Maksimal",
        "description": "320 kbps, Stereo, Bitrate MP3 Tertinggi Tanpa Penurunan Kualitas",
        "bitrate": "320k",
        "channels": 2,
        "clarity_eq": False,
        "normalize": False,
        "sample_rate": 44100
    }
}
PRESETS = AUDIO_PRESETS  # Backward compatibility

# -------------------------------------------------------------
# VIDEO PRESETS & SETTINGS
# -------------------------------------------------------------
VIDEO_RESOLUTIONS = {
    "1080p": {
        "scale": "-2:1080",
        "bitrates": [
            "5000 kbps (Standar Full HD - Rekomendasi)",
            "6000 kbps (High Quality HD)",
            "8000 kbps (Ultra Bitrate)",
            "3500 kbps (Hemat Ukuran)"
        ],
        "default_bitrate": "5000 kbps (Standar Full HD - Rekomendasi)",
        "label": "1080p (Full HD 1920x1080)"
    },
    "720p": {
        "scale": "-2:720",
        "bitrates": [
            "2500 kbps (Standar 720p)",
            "3000 kbps (High Quality 720p)",
            "1800 kbps (Hemat Ukuran)"
        ],
        "default_bitrate": "2500 kbps (Standar 720p)",
        "label": "720p (HD 1280x720)"
    },
    "4K": {
        "scale": "-2:2160",
        "bitrates": [
            "15000 kbps (Standar 4K UHD)",
            "20000 kbps (High Quality 4K)",
            "30000 kbps (Master Quality 4K)"
        ],
        "default_bitrate": "15000 kbps (Standar 4K UHD)",
        "label": "4K (Ultra HD 3840x2160)"
    },
    "Original": {
        "scale": None,
        "bitrates": [
            "Original / Auto (Sesuai File Asal)",
            "2500 kbps (Hemat Ukuran)",
            "5000 kbps (Standar HD)",
            "8000 kbps (Kualitas Tinggi)"
        ],
        "default_bitrate": "Original / Auto (Sesuai File Asal)",
        "label": "Original (Sesuai Asal)"
    }
}

VIDEO_FPS_OPTIONS = [
    "30 FPS (Standar Video)",
    "60 FPS (Super Halus / Motion)",
    "Original (Sesuai File Asal)"
]

VIDEO_CODECS = {
    "H.264 (Universal MP4)": {
        "encoder": "libx264",
        "pix_fmt": "yuv420p",
        "extra_args": ["-movflags", "+faststart"]
    },
    "H.265 / HEVC (Kompresi Hemat ~50%)": {
        "encoder": "libx265",
        "pix_fmt": "yuv420p",
        "extra_args": ["-tag:v", "hvc1", "-movflags", "+faststart"]
    }
}

# -------------------------------------------------------------
# IMAGE PRESETS & SETTINGS
# -------------------------------------------------------------
IMAGE_TARGET_SIZES = {
    "Maks 2 MB (YouTube Thumbnail)": 1.90 * 1024 * 1024,  # ~1.9 MB (stays safely under 2.0 MB YT limit)
    "Maks 1 MB (Web / Medsos)": 0.95 * 1024 * 1024,       # ~970 KB
    "Maks 500 KB (Ultra Ringan)": 480 * 1024,             # ~480 KB
    "Original / Kustom Kualitas": None                    # No file size clamp, uses quality percentage
}

IMAGE_RESOLUTIONS = {
    "1280x720 (16:9 - YouTube HD)": (1280, 720),
    "1920x1080 (16:9 - Full HD)": (1920, 1080),
    "1080x1080 (1:1 - Instagram / Square)": (1080, 1080),
    "800x600 (4:3 - Standar)": (800, 600),
    "640x480 (4:3 - Klasik)": (640, 480),
    "Original (Pertahankan Dimensi Asli)": None,
    "1920x1080 (Full HD Thumbnail)": (1920, 1080),
    "1280x720 (Standar YouTube)": (1280, 720),
    "1280x720 (YouTube Thumbnail HD)": (1280, 720),
    "2560x1440 (2K QHD)": (2560, 1440),
    "3840x2160 (4K UHD)": (3840, 2160)
}

IMAGE_FORMATS = {
    "JPG (Paling Kompatibel - Rekomendasi)": ".jpg",
    "WebP (Super Ringan & Tajam)": ".webp",
    "PNG (Lossless / Terkompresi)": ".png",
    "Format Asli": "same"
}

IMAGE_QUALITY_PRESETS = {
    "Tinggi / Tajam (92% - Rekomendasi)": 92,
    "Maksimal / Studio (98%)": 98,
    "Standar (85%)": 85,
    "Hemat Ukuran (75%)": 75
}


def find_ffmpeg_binary() -> str:
    """Finds the ffmpeg executable from PyInstaller bundle, local bin, imageio-ffmpeg, or system PATH."""
    # 1. PyInstaller onefile temp extract directory
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        meipass_bin = Path(sys._MEIPASS) / "bin" / "ffmpeg.exe"
        if meipass_bin.exists():
            return str(meipass_bin)
        meipass_root = Path(sys._MEIPASS) / "ffmpeg.exe"
        if meipass_root.exists():
            return str(meipass_root)

    # 2. PyInstaller onedir directory or relative to running executable
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).parent
        exe_bin = exe_dir / "bin" / "ffmpeg.exe"
        if exe_bin.exists():
            return str(exe_bin)
        if (exe_dir / "ffmpeg.exe").exists():
            return str(exe_dir / "ffmpeg.exe")

    # 3. Development / source directory
    base_dir = Path(__file__).resolve().parent
    local_bin = base_dir / "bin" / "ffmpeg.exe"
    if local_bin.exists():
        return str(local_bin)

    # 4. Try imageio_ffmpeg
    try:
        import imageio_ffmpeg
        ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
        if ffmpeg_path and os.path.exists(ffmpeg_path):
            return ffmpeg_path
    except Exception:
        pass

    # 5. Check if 'ffmpeg' is in PATH
    try:
        res = subprocess.run(["ffmpeg", "-version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if res.returncode == 0:
            return "ffmpeg"
    except Exception:
        pass

    raise FileNotFoundError("FFmpeg executable tidak ditemukan. Pastikan bin/ffmpeg.exe tersedia.")


def format_bytes(size_bytes: int) -> str:
    """Formats byte count to human-readable string (KB, MB, GB)."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"


def format_duration(seconds: float) -> str:
    """Formats seconds into MM:SS or HH:MM:SS."""
    seconds = max(0, int(seconds))
    h = seconds // 3600
    m = (seconds % 3600) // 60
    s = seconds % 60
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def get_media_info(file_path: str, ffmpeg_bin: Optional[str] = None) -> Dict[str, Any]:
    """
    Extracts metadata, duration, video resolution, sample rate, channels, and bitrate.
    """
    if ffmpeg_bin is None:
        ffmpeg_bin = find_ffmpeg_binary()

    p = Path(file_path)
    if not p.exists():
        raise FileNotFoundError(f"File tidak ditemukan: {file_path}")

    file_size = p.stat().st_size
    info = {
        "file_path": str(p),
        "file_name": p.name,
        "extension": p.suffix.lower(),
        "is_video": p.suffix.lower() in VIDEO_EXTENSIONS,
        "is_image": p.suffix.lower() in IMAGE_EXTENSIONS,
        "file_size": file_size,
        "file_size_formatted": format_bytes(file_size),
        "duration": 0.0,
        "duration_formatted": "00:00",
        "video_codec": None,
        "resolution": None,
        "fps": None,
        "sample_rate": None,
        "channels": None,
        "bitrate_kbps": None
    }

    # For images: extract resolution instantly with Pillow
    if p.suffix.lower() in IMAGE_EXTENSIONS:
        try:
            from PIL import Image
            with Image.open(p) as img:
                info["resolution"] = f"{img.width}x{img.height}"
        except Exception:
            pass
        return info

    startupinfo = None
    if sys.platform == "win32":
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

    proc = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-i", str(p)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        startupinfo=startupinfo
    )

    output = proc.stderr

    # Parse Duration: 00:01:23.45
    dur_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.?\d*)", output)
    if dur_match:
        hours = int(dur_match.group(1))
        minutes = int(dur_match.group(2))
        seconds = float(dur_match.group(3))
        total_sec = hours * 3600 + minutes * 60 + seconds
        info["duration"] = total_sec
        info["duration_formatted"] = format_duration(total_sec)

    # Parse Bitrate: 1411 kb/s
    bit_match = re.search(r"bitrate:\s*(\d+)\s*kb/s", output)
    if bit_match:
        info["bitrate_kbps"] = int(bit_match.group(1))

    # Parse Video stream: Video: hevc, h264, vp9, 1920x1080, 30 fps
    video_match = re.search(r"Stream #\d+:\d+.*Video:\s*(\w+).*?,\s*(\d+x\d+).*?,\s*([\d\.]+)\s*fps", output)
    if video_match:
        info["video_codec"] = video_match.group(1).lower()
        info["resolution"] = video_match.group(2)
        try:
            info["fps"] = float(video_match.group(3))
        except ValueError:
            pass
    elif "Video:" in output:
        # Fallback partial match
        res_m = re.search(r"(\d{3,4}x\d{3,4})", output)
        if res_m:
            info["resolution"] = res_m.group(1)

    # Video stream bitrate (e.g. "..., 30 fps, ... " or "..., 8000 kb/s, 30 fps")
    info["video_bitrate_kbps"] = None
    vline = re.search(r"Stream #\d+:\d+.*Video:.*", output)
    if vline:
        vb = re.search(r"(\d+)\s*kb/s", vline.group(0))
        if vb:
            info["video_bitrate_kbps"] = int(vb.group(1))
        if info["video_codec"] is None:
            vc = re.search(r"Video:\s*(\w+)", vline.group(0))
            if vc:
                info["video_codec"] = vc.group(1).lower()

    # Phone videos store portrait clips as landscape + rotation metadata; FFmpeg auto-rotates,
    # so report the displayed size.
    rot = re.search(r"rotat\w*\s*(?:of|:)\s*(-?\d+(?:\.\d+)?)", output)
    if rot and info["resolution"]:
        if int(round(abs(float(rot.group(1))))) % 180 == 90:
            w, h = info["resolution"].split("x")
            info["resolution"] = f"{h}x{w}"

    # Audio codec (used to decide whether audio can be copied as-is)
    info["audio_codec"] = None
    ac = re.search(r"Stream #\d+:\d+.*Audio:\s*(\w+)", output)
    if ac:
        info["audio_codec"] = ac.group(1).lower()

    # Parse Audio stream
    audio_match = re.search(r"Audio:.*,\s*(\d+)\s*Hz,\s*([^,]+)", output)
    if audio_match:
        info["sample_rate"] = int(audio_match.group(1))
        ch_str = audio_match.group(2).strip().lower()
        if "mono" in ch_str:
            info["channels"] = 1
        elif "stereo" in ch_str:
            info["channels"] = 2
        else:
            info["channels"] = ch_str

    return info

# Backward compatibility alias
get_audio_info = get_media_info


def parse_bitrate_str(bitrate_val: str) -> Optional[str]:
    """Parses strings like '720p - 2500 kbps', '2500k', '5000 kbps' into '2500k'."""
    if not bitrate_val or "auto" in bitrate_val.lower() or "original" in bitrate_val.lower():
        return None
    m = re.search(r"(\d+)\s*(?:kbps|k)?", bitrate_val, re.IGNORECASE)
    if m:
        return f"{m.group(1)}k"
    return None


def resolve_image_format(format_preset: Optional[str], source_ext: str = ".jpg") -> str:
    """Maps any image format label (UI, GUI, CLI) to a target extension: .jpg, .png, or .webp."""
    label = str(format_preset or "").lower()
    if label in IMAGE_FORMATS.values() and label != "same":
        ext = label
    elif "webp" in label:
        ext = ".webp"
    elif "png" in label:
        ext = ".png"
    elif "asli" in label or "same" in label or "original" in label:
        ext = source_ext.lower()
    else:
        ext = ".jpg"
    if ext == ".jpeg":
        ext = ".jpg"
    # Pillow branch below only writes JPEG, WEBP, or PNG; anything else is saved as PNG.
    if ext not in (".jpg", ".webp", ".png"):
        ext = ".png"
    return ext


def resolve_image_target_bytes(target_size_preset: Optional[str]) -> Optional[float]:
    """Parses labels like 'Maks 2 MB (...)', 'Maks 500 KB' into a byte limit (slightly under the limit)."""
    if target_size_preset in IMAGE_TARGET_SIZES:
        return IMAGE_TARGET_SIZES[target_size_preset]
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(MB|KB)", str(target_size_preset or ""), re.IGNORECASE)
    if not m:
        return None
    val = float(m.group(1).replace(",", "."))
    unit = 1024 * 1024 if m.group(2).upper() == "MB" else 1024
    return val * unit * 0.95


def resolve_image_quality(quality_preset: Optional[str]) -> int:
    """Parses labels like 'Tinggi / Tajam (92% - Rekomendasi)' into an integer quality."""
    if quality_preset in IMAGE_QUALITY_PRESETS:
        return IMAGE_QUALITY_PRESETS[quality_preset]
    m = re.search(r"(\d{2,3})\s*%", str(quality_preset or ""))
    if m:
        return max(10, min(100, int(m.group(1))))
    return 92


def _unique_path(target_p: Path) -> Path:
    """Returns target_p, or 'name (2).ext', 'name (3).ext'... if the file already exists."""
    if not target_p.exists():
        return target_p
    n = 2
    while True:
        cand = target_p.with_name(f"{target_p.stem} ({n}){target_p.suffix}")
        if not cand.exists():
            return cand
        n += 1


def resolve_output_path(
    input_path: Optional[Any] = None,
    output_dir: Optional[Any] = None,
    custom_name: str = "",
    index: int = 1,
    target_ext: str = ".mp4",
    auto_subfolder: bool = True,
    source_path: Optional[Any] = None,
    custom_base_name: Optional[str] = None,
    avoid_overwrite: bool = True,
    reserved: Optional[set] = None
) -> Path:
    """
    Resolves the destination path.
    If output_dir is provided, saves to that folder.
    If output_dir is None:
      - If auto_subfolder is True: automatically creates & saves to <input_path.parent>/output/
      - Otherwise: saves to <input_path.parent>/
    If custom_name is provided, names files sequentially:
    e.g. stream -> stream_1.mp4, stream_2.mp4...
    Otherwise preserves original file stem with target extension.
    """
    if input_path is None and source_path is not None:
        input_path = source_path
    if input_path is None:
        raise ValueError("input_path must be provided")

    in_p = Path(input_path).resolve()

    if custom_base_name is not None:
        custom_name = custom_base_name

    if output_dir:
        out_dir = Path(output_dir).resolve()
    elif auto_subfolder:
        out_dir = in_p.parent / "output"
    else:
        out_dir = in_p.parent

    out_dir.mkdir(parents=True, exist_ok=True)

    custom_name = (custom_name or "").strip()
    if custom_name:
        filename = f"{custom_name}_{index}{target_ext}"
    else:
        filename = f"{in_p.stem}{target_ext}"

    target_p = out_dir / filename

    # Avoid self-overwrite if input is same format in same folder
    if target_p.resolve() == in_p.resolve():
        target_p = out_dir / f"{in_p.stem}_converted{target_ext}"

    if avoid_overwrite:
        # Never overwrite an existing file, nor a file reserved earlier in the same batch
        # (e.g. 'a.webm' and 'a.mkv' would both become 'a.mp4').
        reserved = reserved if reserved is not None else set()
        cand = _unique_path(target_p)
        n = 2
        while str(cand).lower() in reserved:
            cand = _unique_path(target_p.with_name(f"{target_p.stem} ({n}){target_p.suffix}"))
            n += 1
        target_p = cand
        reserved.add(str(target_p).lower())

    return target_p


class MediaConverter:
    def __init__(self, ffmpeg_bin: Optional[str] = None):
        self.ffmpeg_bin = ffmpeg_bin or find_ffmpeg_binary()
        self.current_process: Optional[subprocess.Popen] = None
        self._cancelled = False

    def cancel(self):
        """Cancels the currently running conversion process."""
        self._cancelled = True
        if self.current_process and self.current_process.poll() is None:
            try:
                self.current_process.terminate()
                time.sleep(0.1)
                if self.current_process.poll() is None:
                    self.current_process.kill()
            except Exception:
                pass

    def convert_audio(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        bitrate: str = "128k",
        channels: Optional[int] = None,
        sample_rate: int = 44100,
        clarity_eq: bool = False,
        normalize: bool = False,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        is_cancelled: Optional[Callable[[], bool]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Converts an audio/video file to MP3."""
        self._cancelled = False
        in_p = Path(input_path).resolve()
        if not in_p.exists():
            raise FileNotFoundError(f"Input file tidak ditemukan: {input_path}")

        if output_path is None:
            out_p = in_p.with_suffix(".mp3")
            if out_p == in_p:
                out_p = in_p.with_stem(f"{in_p.stem}_converted")
        else:
            out_p = Path(output_path).resolve()

        out_p.parent.mkdir(parents=True, exist_ok=True)

        info = get_media_info(str(in_p), self.ffmpeg_bin)
        total_duration = info["duration"]
        orig_size = info["file_size"]

        filters = []
        if clarity_eq:
            filters.append("highpass=f=80,equalizer=f=3000:t=q:w=1.5:g=3.5,treble=g=1.5:f=10000")
        if normalize:
            filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")

        cmd = [
            self.ffmpeg_bin,
            "-y",
            "-hide_banner",
            "-i", str(in_p),
            "-vn",
            "-c:a", "libmp3lame",
            "-b:a", bitrate,
        ]

        if channels:
            cmd.extend(["-ac", str(channels)])
        if sample_rate:
            cmd.extend(["-ar", str(sample_rate)])
        if filters:
            cmd.extend(["-af", ",".join(filters)])

        cmd.append(str(out_p))

        return self._execute_ffmpeg(cmd, in_p, out_p, orig_size, total_duration, progress_callback, is_cancelled)

    # Alias for backward compatibility
    convert_file = convert_audio

    def convert_video(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        resolution: str = "720p",
        bitrate_preset: str = "720p - 2500 kbps",
        fps: str = "30",
        codec: str = "H.264 (Universal MP4)",
        progress_callback: Optional[Callable[[float, str], None]] = None,
        bitrate: Optional[str] = None,
        is_cancelled: Optional[Callable[[], bool]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Converts video files (WebM, MKV, MP4, MOV, HEVC, etc.) to MP4.
        """
        if bitrate is not None:
            bitrate_preset = bitrate
        self._cancelled = False
        in_p = Path(input_path).resolve()
        if not in_p.exists():
            raise FileNotFoundError(f"Input video tidak ditemukan: {input_path}")

        if output_path is None:
            out_p = in_p.with_suffix(".mp4")
            if out_p == in_p:
                out_p = in_p.with_stem(f"{in_p.stem}_converted")
        else:
            out_p = Path(output_path).resolve()

        out_p.parent.mkdir(parents=True, exist_ok=True)

        info = get_media_info(str(in_p), self.ffmpeg_bin)
        total_duration = info["duration"]
        orig_size = info["file_size"]

        cmd = [
            self.ffmpeg_bin,
            "-y",
            "-hide_banner",
            "-i", str(in_p),
        ]

        # Video Codec (match by exact key, else by keyword so any UI label works)
        codec_str = codec if isinstance(codec, str) else str(codec)
        codec_info = VIDEO_CODECS.get(codec_str)
        if not codec_info:
            if "265" in codec_str or "hevc" in codec_str.lower():
                codec_info = VIDEO_CODECS["H.265 / HEVC (Kompresi Hemat ~50%)"]
            else:
                codec_info = VIDEO_CODECS["H.264 (Universal MP4)"]
        is_hevc = codec_info["encoder"] == "libx265"

        # Source dimensions (displayed orientation)
        src_w = src_h = None
        if info.get("resolution"):
            try:
                src_w, src_h = (int(x) for x in info["resolution"].split("x"))
            except ValueError:
                src_w = src_h = None
        src_fps = info.get("fps")

        # Resolution: the preset is the SHORT side (1080p = 1080 for landscape and portrait).
        # Never upscale: if the source is already at or below the target, keep its size.
        res_cfg = VIDEO_RESOLUTIONS.get(resolution, VIDEO_RESOLUTIONS["Original"])
        scale_filter = None
        if res_cfg.get("scale"):
            target_short = int(res_cfg["scale"].split(":")[1])
            if src_w and src_h:
                if min(src_w, src_h) > target_short:
                    scale_filter = f"scale=-2:{target_short}" if src_w >= src_h else f"scale={target_short}:-2"
            else:
                scale_filter = f"scale='if(gte(iw,ih),-2,{target_short})':'if(gte(iw,ih),{target_short},-2)'"

        # Framerate: only reduce, never invent duplicate frames (30 -> 60 just bloats the file).
        target_fps = None
        fps_s = str(fps)
        if "60" in fps_s:
            target_fps = 60
        elif "30" in fps_s:
            target_fps = 30
        if target_fps and src_fps and src_fps <= target_fps + 0.5:
            target_fps = None

        # Bitrate mode:
        #   explicit number  -> that bitrate, but never above the source (no point bloating)
        #   "Original"       -> copy the video stream untouched when nothing needs changing,
        #                       otherwise match the source bitrate
        #   "Auto" / empty   -> constant quality (CRF), visually near-lossless
        bitrate_label = str(bitrate_preset or "")
        bitrate_parsed = parse_bitrate_str(bitrate_label)
        wants_original = "original" in bitrate_label.lower() or "sumber" in bitrate_label.lower()
        src_codec = (info.get("video_codec") or "").lower()
        same_codec = (src_codec in ("h264",) and not is_hevc) or (src_codec in ("hevc", "h265") and is_hevc)

        if wants_original and same_codec and not scale_filter and not target_fps:
            # Nothing to change: remux without re-encoding = zero quality loss, very fast.
            cmd.extend(["-map", "0:v:0", "-map", "0:a?", "-c:v", "copy"])
            if is_hevc:
                cmd.extend(["-tag:v", "hvc1"])
            if (info.get("audio_codec") or "") in ("aac", "mp3"):
                cmd.extend(["-c:a", "copy"])
            else:
                cmd.extend(["-c:a", "aac", "-b:a", "192k"])
            cmd.extend(["-movflags", "+faststart", str(out_p)])
            return self._execute_ffmpeg(cmd, in_p, out_p, orig_size, total_duration, progress_callback, is_cancelled)

        if scale_filter:
            cmd.extend(["-vf", scale_filter])
        if target_fps:
            cmd.extend(["-r", str(target_fps)])

        cmd.extend(["-c:v", codec_info["encoder"], "-preset", "medium"])
        cmd.extend(["-pix_fmt", codec_info["pix_fmt"]])
        if codec_info.get("extra_args"):
            cmd.extend(codec_info["extra_args"])

        src_vbr = info.get("video_bitrate_kbps") or info.get("bitrate_kbps")
        if bitrate_parsed:
            kbps = int(bitrate_parsed[:-1])
            if src_vbr and not scale_filter and kbps > src_vbr:
                kbps = src_vbr  # higher than the source only makes the file bigger, not better
            cmd.extend(["-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.5)}k", "-bufsize", f"{kbps * 2}k"])
        elif wants_original and src_vbr:
            cmd.extend(["-b:v", f"{src_vbr}k", "-maxrate", f"{int(src_vbr * 1.5)}k", "-bufsize", f"{src_vbr * 2}k"])
        else:
            cmd.extend(["-crf", "20" if is_hevc else "18"])
            if src_vbr:
                # Constant quality, but never spend more bits than the source had:
                # the output can't look better than the source, it would only get bigger.
                cmd.extend(["-maxrate", f"{src_vbr}k", "-bufsize", f"{src_vbr * 2}k"])

        # Audio: keep AAC as-is, otherwise encode AAC 192k
        if (info.get("audio_codec") or "") == "aac":
            cmd.extend(["-c:a", "copy"])
        else:
            cmd.extend(["-c:a", "aac", "-b:a", "192k"])

        cmd.append(str(out_p))

        return self._execute_ffmpeg(cmd, in_p, out_p, orig_size, total_duration, progress_callback, is_cancelled)

    def _execute_ffmpeg(
        self,
        cmd: List[str],
        in_p: Path,
        out_p: Path,
        orig_size: int,
        total_duration: float,
        progress_callback: Optional[Callable[[float, str], None]] = None,
        is_cancelled: Optional[Callable[[], bool]] = None
    ) -> Dict[str, Any]:
        startupinfo = None
        if sys.platform == "win32":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

        if progress_callback:
            progress_callback(0.0, "Memulai proses...")

        start_time = time.time()

        self.current_process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
            startupinfo=startupinfo
        )

        time_pattern = re.compile(r"time=(\d+):(\d+):(\d+\.?\d*)")
        stderr_output = []

        while True:
            if self._cancelled or (is_cancelled and is_cancelled()):
                self.current_process.terminate()
                try:
                    # Wait so Windows releases the file lock before deleting the partial output.
                    self.current_process.wait(timeout=5)
                except Exception:
                    try:
                        self.current_process.kill()
                        self.current_process.wait(timeout=5)
                    except Exception:
                        pass
                if out_p.exists():
                    try:
                        out_p.unlink()
                    except Exception:
                        pass
                raise InterruptedError("Proses konversi dibatalkan oleh pengguna.")

            line = self.current_process.stderr.readline()
            if not line and self.current_process.poll() is not None:
                break
            if line:
                stderr_output.append(line)
                if total_duration > 0 and progress_callback:
                    match = time_pattern.search(line)
                    if match:
                        cur_hours = int(match.group(1))
                        cur_min = int(match.group(2))
                        cur_sec = float(match.group(3))
                        cur_time = cur_hours * 3600 + cur_min * 60 + cur_sec
                        pct = min(99.0, (cur_time / total_duration) * 100.0)
                        progress_callback(pct, f"Memproses... {pct:.1f}%")

        ret = self.current_process.poll()
        self.current_process = None

        if ret != 0:
            err_msg = "".join(stderr_output[-10:])
            raise RuntimeError(f"FFmpeg gagal mengonversi (kode {ret}):\n{err_msg}")

        if progress_callback:
            progress_callback(100.0, "Selesai!")

        new_size = out_p.stat().st_size if out_p.exists() else 0
        diff_size = orig_size - new_size
        savings_percent = ((orig_size - new_size) / orig_size * 100.0) if orig_size > 0 else 0.0

        return {
            "status": "success",
            "input_file": str(in_p),
            "output_file": str(out_p),
            "original_size": orig_size,
            "original_size_formatted": format_bytes(orig_size),
            "new_size": new_size,
            "new_size_formatted": format_bytes(new_size),
            "saved_bytes": diff_size,
            "saved_formatted": format_bytes(abs(diff_size)),
            "savings_percent": round(savings_percent, 1),
            "duration": total_duration,
            "duration_formatted": format_duration(total_duration),
            "elapsed_seconds": round(time.time() - start_time, 2)
        }

    def compress_image(
        self,
        input_path: str,
        output_path: Optional[str] = None,
        target_size_preset: str = "Maks 2 MB (YouTube Thumbnail)",
        resolution_preset: str = "1280x720 (16:9 - YouTube HD)",
        format_preset: str = "JPG (Paling Kompatibel - Rekomendasi)",
        quality_preset: str = "Tinggi / Tajam (92% - Rekomendasi)",
        crop_to_ratio: bool = False,
        progress_callback: Optional[Callable[[float, str], None]] = None
    ) -> Dict[str, Any]:
        """
        Compresses and optimizes images (JPEG, PNG, WebP) with target size clamping (<2MB YouTube thumbnail ready).
        Uses Pillow with smart iterative binary-search quality tuning, optional resolution scaling, and 16:9 / dimension center-crop.
        """
        from PIL import Image, ImageOps
        import io

        self._cancelled = False
        start_time = time.time()

        if progress_callback:
            progress_callback(10.0, "Membuka gambar...")

        in_p = Path(input_path).resolve()
        if not in_p.exists():
            raise FileNotFoundError(f"File gambar tidak ditemukan: {input_path}")

        orig_size = in_p.stat().st_size

        # Determine target extension
        target_ext = resolve_image_format(format_preset, in_p.suffix)

        if output_path is None:
            out_p = in_p.with_suffix(target_ext)
            if out_p == in_p:
                out_p = in_p.with_name(f"{in_p.stem}_compressed{target_ext}")
        else:
            out_p = Path(output_path).resolve()

        out_p.parent.mkdir(parents=True, exist_ok=True)

        if self._cancelled:
            raise InterruptedError("Proses konversi dibatalkan oleh pengguna.")

        # Open and orient image correctly
        im = Image.open(in_p)
        try:
            im = ImageOps.exif_transpose(im)
        except Exception:
            pass

        # Handle resolution scaling & center-crop
        target_dim = IMAGE_RESOLUTIONS.get(resolution_preset)
        if not target_dim and resolution_preset and "original" not in str(resolution_preset).lower():
            m = re.search(r"(\d+)\s*[xX*]\s*(\d+)", str(resolution_preset))
            if m:
                target_dim = (int(m.group(1)), int(m.group(2)))

        if crop_to_ratio:
            if progress_callback:
                progress_callback(30.0, "Memotong gambar ke rasio pas (Center Crop)...")
            if target_dim:
                max_w, max_h = target_dim
                im = ImageOps.fit(im, (max_w, max_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
            else:
                # If target resolution is Original, center crop to 16:9 aspect ratio centered
                w, h = im.size
                target_ratio = 16.0 / 9.0
                curr_ratio = w / h if h > 0 else target_ratio
                if curr_ratio > target_ratio:
                    new_w = int(round(h * target_ratio))
                    im = ImageOps.fit(im, (new_w, h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
                elif curr_ratio < target_ratio:
                    new_h = int(round(w / target_ratio))
                    im = ImageOps.fit(im, (w, new_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
        elif target_dim:
            max_w, max_h = target_dim
            if im.width > max_w or im.height > max_h:
                if progress_callback:
                    progress_callback(30.0, f"Menyesuaikan resolusi ({max_w}x{max_h})...")
                im.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)

        max_bytes = resolve_image_target_bytes(target_size_preset)
        start_quality = resolve_image_quality(quality_preset)

        if progress_callback:
            progress_callback(50.0, "Mengoptimalkan kompresi...")

        # Compression by format
        if target_ext in (".jpg", ".jpeg"):
            # Handle alpha / transparent background by pasting on white background
            if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if im.mode == "P":
                    im = im.convert("RGBA")
                bg.paste(im, mask=im.split()[-1])
                work_im = bg
            elif im.mode != "RGB":
                work_im = im.convert("RGB")
            else:
                work_im = im.copy()

            if max_bytes is None:
                work_im.save(out_p, format="JPEG", quality=start_quality, progressive=True, optimize=True, subsampling="4:2:0")
            else:
                best_buf = None
                # Up to 3 downscale attempts if image is exceptionally large
                for _ in range(12):
                    if self._cancelled:
                        raise InterruptedError("Proses konversi dibatalkan.")
                    low_q, high_q = 30, min(start_quality, 98)
                    for _ in range(6):
                        mid_q = (low_q + high_q) // 2
                        b = io.BytesIO()
                        work_im.save(b, format="JPEG", quality=mid_q, progressive=True, optimize=True, subsampling="4:2:0")
                        sz = b.getbuffer().nbytes
                        if sz <= max_bytes:
                            best_buf = b
                            low_q = mid_q + 1
                        else:
                            high_q = mid_q - 1
                    if best_buf:
                        break
                    # Downscale slightly and retry
                    new_w = int(work_im.width * 0.85)
                    new_h = int(work_im.height * 0.85)
                    if new_w < 320 or new_h < 240:
                        break
                    work_im = work_im.resize((new_w, new_h), Image.Resampling.LANCZOS)

                if best_buf:
                    with open(out_p, "wb") as f:
                        f.write(best_buf.getvalue())
                else:
                    work_im.save(out_p, format="JPEG", quality=35, progressive=True, optimize=True, subsampling="4:2:0")

        elif target_ext == ".webp":
            work_im = im.copy()
            if max_bytes is None:
                work_im.save(out_p, format="WEBP", quality=start_quality, method=6)
            else:
                best_buf = None
                for _ in range(12):
                    if self._cancelled:
                        raise InterruptedError("Proses konversi dibatalkan.")
                    low_q, high_q = 30, min(start_quality, 98)
                    for _ in range(6):
                        mid_q = (low_q + high_q) // 2
                        b = io.BytesIO()
                        work_im.save(b, format="WEBP", quality=mid_q, method=6)
                        sz = b.getbuffer().nbytes
                        if sz <= max_bytes:
                            best_buf = b
                            low_q = mid_q + 1
                        else:
                            high_q = mid_q - 1
                    if best_buf:
                        break
                    new_w = int(work_im.width * 0.85)
                    new_h = int(work_im.height * 0.85)
                    if new_w < 320 or new_h < 240:
                        break
                    work_im = work_im.resize((new_w, new_h), Image.Resampling.LANCZOS)

                if best_buf:
                    with open(out_p, "wb") as f:
                        f.write(best_buf.getvalue())
                else:
                    work_im.save(out_p, format="WEBP", quality=35, method=6)

        else:
            # PNG / Lossless / Other
            work_im = im.copy()
            if max_bytes is None:
                work_im.save(out_p, format="PNG", optimize=True)
            else:
                b = io.BytesIO()
                work_im.save(b, format="PNG", optimize=True)
                if b.getbuffer().nbytes <= max_bytes:
                    with open(out_p, "wb") as f:
                        f.write(b.getvalue())
                else:
                    # Quantize to 256 colors
                    try:
                        quantized = work_im.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
                        b_q = io.BytesIO()
                        quantized.save(b_q, format="PNG", optimize=True)
                        if b_q.getbuffer().nbytes <= max_bytes:
                            with open(out_p, "wb") as f:
                                f.write(b_q.getvalue())
                        else:
                            work_im.thumbnail((int(work_im.width * 0.8), int(work_im.height * 0.8)), Image.Resampling.LANCZOS)
                            quantized = work_im.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
                            quantized.save(out_p, format="PNG", optimize=True)
                    except Exception:
                        work_im.save(out_p, format="PNG", optimize=True)

        if progress_callback:
            progress_callback(100.0, "Selesai!")

        new_size = out_p.stat().st_size if out_p.exists() else 0
        diff_size = orig_size - new_size
        savings_percent = ((orig_size - new_size) / orig_size * 100.0) if orig_size > 0 else 0.0

        return {
            "status": "success",
            "input_file": str(in_p),
            "output_file": str(out_p),
            "original_size": orig_size,
            "original_size_formatted": format_bytes(orig_size),
            "new_size": new_size,
            "new_size_formatted": format_bytes(new_size),
            "saved_bytes": diff_size,
            "saved_formatted": format_bytes(abs(diff_size)),
            "savings_percent": round(savings_percent, 1),
            "duration": 0.0,
            "duration_formatted": "00:00",
            "elapsed_seconds": round(time.time() - start_time, 2),
            "resolution": f"{work_im.width}x{work_im.height}"
        }


# Backward compatibility alias
AudioConverter = MediaConverter

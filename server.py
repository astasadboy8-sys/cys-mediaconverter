"""
server.py — Localhost Backend Server for CYS MediaConverter Web-Desktop
Connects Flask REST API and SSE to converter_engine.py:
  - Audio, Video, Image, and Extraction conversion
  - Native file/folder picker dialogs
  - Real-time progress updates via Server-Sent Events (SSE)
"""

import os
import sys
import json
import time
import queue
import threading
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional

from flask import Flask, request, jsonify, send_from_directory, Response

def get_bundle_dir() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS).resolve()
    return Path(__file__).resolve().parent

BASE_DIR = str(get_bundle_dir())
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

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
    parse_bitrate_str,
    resolve_output_path,
    resolve_image_format
)

app = Flask(__name__, static_folder=None)
WEB_DIR = os.path.join(BASE_DIR, "web")
ASSETS_DIR = BASE_DIR  # app_icon.png and app_icon.ico are in root

# Shared progress queue & cancellation flag
progress_queue: queue.Queue = queue.Queue()
active_cancel_event = threading.Event()
active_converter: Optional[MediaConverter] = None
is_converting_lock = threading.Lock()


# ── Static & HTML Routes ─────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(WEB_DIR, "index.html")

@app.route("/static/<path:filename>")
def serve_static(filename):
    return send_from_directory(WEB_DIR, filename)

@app.route("/assets/<path:filename>")
def serve_assets(filename):
    # Check if in assets folder or root
    assets_sub = os.path.join(BASE_DIR, "assets")
    if os.path.isdir(assets_sub) and os.path.isfile(os.path.join(assets_sub, filename)):
        return send_from_directory(assets_sub, filename)
    return send_from_directory(BASE_DIR, filename)


# ── Presets API ──────────────────────────────────────────────────
@app.route("/api/presets", methods=["GET"])
def get_presets():
    return jsonify({
        "video_resolutions": VIDEO_RESOLUTIONS,
        "video_fps": VIDEO_FPS_OPTIONS,
        "video_codecs": list(VIDEO_CODECS.keys()),
        "audio_presets": AUDIO_PRESETS,
        "image_target_sizes": list(IMAGE_TARGET_SIZES.keys()),
        "image_resolutions": list(IMAGE_RESOLUTIONS.keys()),
        "image_formats": list(IMAGE_FORMATS.keys()),
        "image_quality": list(IMAGE_QUALITY_PRESETS.keys())
    })


# ── Native Dialog & File Inspection Routes ───────────────────────
def _get_file_type(ext: str) -> str:
    ext = ext.lower()
    if ext in VIDEO_EXTENSIONS:
        return "video"
    if ext in AUDIO_EXTENSIONS:
        return "audio"
    if ext in IMAGE_EXTENSIONS:
        return "image"
    return "media"

@app.route("/api/browse_files", methods=["POST"])
def browse_files():
    """Opens native Windows file dialog to pick media files."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        file_types = [
            ("Semua File Media", "*.mp4;*.mkv;*.webm;*.avi;*.mov;*.flv;*.wmv;*.m4v;*.hevc;*.h265;*.ts;*.wav;*.mp3;*.aac;*.m4a;*.flac;*.ogg;*.wma;*.opus;*.jpg;*.jpeg;*.png;*.webp;*.bmp;*.tiff"),
            ("File Video", "*.mp4;*.mkv;*.webm;*.avi;*.mov;*.flv;*.wmv;*.m4v;*.hevc;*.h265;*.ts;*.3gp"),
            ("File Audio", "*.wav;*.mp3;*.aac;*.m4a;*.flac;*.ogg;*.wma;*.opus;*.aiff;*.amr"),
            ("File Gambar", "*.jpg;*.jpeg;*.png;*.webp;*.bmp;*.tiff"),
            ("Semua File", "*.*")
        ]

        paths = filedialog.askopenfilenames(
            title="Pilih File Video, Audio, atau Gambar",
            filetypes=file_types,
            master=root
        )
        root.destroy()

        results = []
        for p in paths:
            if os.path.isfile(p):
                size = os.path.getsize(p)
                ext = Path(p).suffix.lower()
                results.append({
                    "path": p,
                    "name": os.path.basename(p),
                    "size": size,
                    "type": _get_file_type(ext)
                })
        return jsonify({"files": results})
    except Exception as e:
        return jsonify({"files": [], "error": str(e)})


@app.route("/api/browse_folder", methods=["POST"])
def browse_folder_media():
    """Opens native Windows directory dialog and scans for media files."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        folder = filedialog.askdirectory(title="Pilih Folder Sumber Media", master=root)
        root.destroy()

        if not folder or not os.path.isdir(folder):
            return jsonify({"files": []})

        results = []
        for root_dir, _, filenames in os.walk(folder):
            for fname in filenames:
                ext = Path(fname).suffix.lower()
                if ext in SUPPORTED_EXTENSIONS:
                    full_p = os.path.join(root_dir, fname)
                    if os.path.isfile(full_p):
                        size = os.path.getsize(full_p)
                        results.append({
                            "path": full_p,
                            "name": fname,
                            "size": size,
                            "type": _get_file_type(ext)
                        })
        return jsonify({"files": results, "folder": folder})
    except Exception as e:
        return jsonify({"files": [], "error": str(e)})


@app.route("/api/select_output_dir", methods=["POST"])
def select_output_dir():
    """Opens native Windows dialog to choose output folder."""
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        folder = filedialog.askdirectory(title="Pilih Folder Output Tujuan", master=root)
        root.destroy()
        return jsonify({"folder": folder if folder else None})
    except Exception as e:
        return jsonify({"folder": None, "error": str(e)})


@app.route("/api/inspect_files", methods=["POST"])
def inspect_files():
    """Takes dropped file paths and returns valid media file items."""
    data = request.json or {}
    paths = data.get("paths", [])
    results = []

    for p in paths:
        if not p or not os.path.exists(p):
            continue
        if os.path.isfile(p):
            ext = Path(p).suffix.lower()
            if ext in SUPPORTED_EXTENSIONS:
                size = os.path.getsize(p)
                results.append({
                    "path": p,
                    "name": os.path.basename(p),
                    "size": size,
                    "type": _get_file_type(ext)
                })
        elif os.path.isdir(p):
            for root_dir, _, filenames in os.walk(p):
                for fname in filenames:
                    ext = Path(fname).suffix.lower()
                    if ext in SUPPORTED_EXTENSIONS:
                        fp = os.path.join(root_dir, fname)
                        if os.path.isfile(fp):
                            size = os.path.getsize(fp)
                            results.append({
                                "path": fp,
                                "name": fname,
                                "size": size,
                                "type": _get_file_type(ext)
                            })
    return jsonify({"files": results})


@app.route("/api/open_folder", methods=["POST"])
def open_folder():
    """Opens the output directory in Windows File Explorer."""
    data = request.json or {}
    folder = data.get("folder", "").strip()

    if not folder or not os.path.exists(folder):
        folder = os.path.expanduser("~")

    try:
        if sys.platform == "win32":
            os.startfile(folder)
        else:
            subprocess.Popen(["xdg-open", folder])
        return jsonify({"status": "ok"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ── Conversion Route & Worker ────────────────────────────────────
@app.route("/api/convert", methods=["POST"])
def start_conversion():
    global active_converter

    data = request.json or {}
    mode = data.get("mode", "video")
    files = data.get("files", [])
    settings = data.get("settings", {})
    auto_subfolder = bool(data.get("auto_subfolder", True))
    custom_output_dir = data.get("custom_output_dir")

    if not files:
        return jsonify({"error": "Daftar berkas tidak boleh kosong"}), 400

    if not is_converting_lock.acquire(blocking=False):
        return jsonify({"error": "Proses konversi sedang berjalan"}), 409

    active_cancel_event.clear()

    # Clear progress queue
    while not progress_queue.empty():
        try:
            progress_queue.get_nowait()
        except queue.Empty:
            break

    def _worker():
        global active_converter
        try:
            active_converter = MediaConverter()
            total_files = len(files)
            last_out_dir = None

            total_orig_bytes = 0
            total_new_bytes = 0
            successful_count = 0

            # Determine target extension
            if mode == "video":
                target_ext = ".mp4"
            elif mode in ("audio", "extract"):
                target_ext = ".mp3"
            elif mode == "image":
                target_ext = None  # resolved per file (format "asli" depends on the source)
            else:
                target_ext = ".mp4"

            custom_name = settings.get("custom_name", "").strip() or None
            reserved_outputs = set()

            for idx, file_path in enumerate(files):
                if active_cancel_event.is_set():
                    progress_queue.put({
                        "status_text": "Konversi dibatalkan oleh pengguna.",
                        "log": "[CANCEL] Konversi dihentikan.",
                        "done": True
                    })
                    break

                if not os.path.isfile(file_path):
                    progress_queue.put({
                        "item_index": idx,
                        "item_status": "error",
                        "log": f"[ERROR] Berkas tidak ditemukan: {file_path}"
                    })
                    continue

                orig_size = os.path.getsize(file_path)
                total_orig_bytes += orig_size
                base_name = os.path.basename(file_path)

                # Resolve output file path
                file_ext = target_ext or resolve_image_format(settings.get("format", "JPG"), Path(file_path).suffix)
                output_path = resolve_output_path(
                    source_path=file_path,
                    target_ext=file_ext,
                    reserved=reserved_outputs,
                    output_dir=custom_output_dir,
                    auto_subfolder=auto_subfolder,
                    custom_base_name=custom_name,
                    index=idx + 1
                )
                last_out_dir = str(Path(output_path).parent)

                progress_queue.put({
                    "item_index": idx,
                    "item_status": "processing",
                    "status_text": f"Mengonversi ({idx + 1}/{total_files}): {base_name}...",
                    "log": f"[{idx + 1}/{total_files}] Memulai: {base_name} -> {os.path.basename(output_path)}",
                    "percent": (idx / total_files) * 100,
                    "last_output_dir": last_out_dir
                })

                def _item_progress(pct: float, speed: str = "", eta: str = ""):
                    overall = ((idx + (pct / 100.0)) / total_files) * 100
                    status_str = f"Mengonversi ({idx + 1}/{total_files}): {base_name} ({pct:.0f}%)"
                    if speed:
                        status_str += f" - {speed}"
                    progress_queue.put({
                        "percent": overall,
                        "status_text": status_str
                    })

                success = False
                err_msg = ""

                try:
                    if mode == "video":
                        res_val = settings.get("resolution", "720p")
                        fps_val = settings.get("fps", "30")
                        codec_val = str(settings.get("codec", "H.264 (Universal MP4)"))
                        # Pass the label through: the engine understands "Auto" (CRF quality)
                        # and "Original" (copy / match source) as well as plain numbers.
                        br_val = str(settings.get("bitrate", "Auto"))

                        success = active_converter.convert_video(
                            input_path=file_path,
                            output_path=output_path,
                            resolution=res_val,
                            bitrate=br_val,
                            fps=fps_val,
                            codec=codec_val,
                            progress_callback=_item_progress,
                            is_cancelled=lambda: active_cancel_event.is_set()
                        )

                    elif mode in ("audio", "extract"):
                        br_raw = settings.get("bitrate", "192k")
                        br_val = parse_bitrate_str(br_raw) or "192k"
                        ch_str = settings.get("channels", "Stereo")
                        if "Mono" in ch_str:
                            channels = 1
                        elif "Asli" in ch_str or "Original" in ch_str:
                            channels = None  # keep the source's channel layout
                        else:
                            channels = 2
                        clarity = bool(settings.get("clarity", False))
                        norm = bool(settings.get("normalize", False))

                        success = active_converter.convert_audio(
                            input_path=file_path,
                            output_path=output_path,
                            bitrate=br_val,
                            channels=channels,
                            clarity_eq=clarity,
                            normalize=norm,
                            sample_rate=44100,
                            progress_callback=_item_progress,
                            is_cancelled=lambda: active_cancel_event.is_set()
                        )

                    elif mode == "image":
                        target_str = settings.get("target_size", "Maks 2 MB (YouTube Thumbnail)")
                        res_str = settings.get("resolution", "1280x720 (16:9 - YouTube HD)")
                        fmt_str = settings.get("format", "JPG (Paling Kompatibel - Rekomendasi)")
                        qual_str = settings.get("quality", "Tinggi / Tajam (92% - Rekomendasi)")
                        crop_16_9 = bool(settings.get("crop_16_9", False))

                        res = active_converter.compress_image(
                            input_path=file_path,
                            output_path=output_path,
                            target_size_preset=target_str,
                            resolution_preset=res_str,
                            format_preset=fmt_str,
                            quality_preset=qual_str,
                            crop_to_ratio=crop_16_9,
                            progress_callback=lambda pct, msg="": _item_progress(pct)
                        )
                        success = bool(res and os.path.isfile(output_path))

                except Exception as exc:
                    success = False
                    err_msg = str(exc)

                if active_cancel_event.is_set():
                    progress_queue.put({
                        "item_index": idx,
                        "item_status": "error",
                        "status_text": "Konversi dibatalkan.",
                        "log": f"[CANCEL] Dibatalkan pada file: {base_name}"
                    })
                    break

                if success and os.path.isfile(output_path):
                    new_size = os.path.getsize(output_path)
                    total_new_bytes += new_size
                    successful_count += 1
                    diff = orig_size - new_size
                    if diff > 0 and orig_size > 0:
                        pct = (diff / orig_size) * 100
                        savings_str = f"-{pct:.1f}% ({format_bytes(diff)})"
                    elif diff < 0:
                        savings_str = f"+{format_bytes(abs(diff))}"
                    else:
                        savings_str = "0%"

                    progress_queue.put({
                        "item_index": idx,
                        "item_status": "done",
                        "result_size": new_size,
                        "savings_str": savings_str,
                        "log": f"✓ Sukses: {base_name} ({format_bytes(orig_size)} -> {format_bytes(new_size)}, {savings_str})"
                    })
                else:
                    progress_queue.put({
                        "item_index": idx,
                        "item_status": "error",
                        "log": f"✕ Gagal: {base_name} {err_msg}"
                    })

            # Calculate total summary
            total_savings_str = ""
            if successful_count > 0:
                saved_total = total_orig_bytes - total_new_bytes
                if saved_total > 0 and total_orig_bytes > 0:
                    pct_total = (saved_total / total_orig_bytes) * 100
                    total_savings_str = f"Hemat total: {format_bytes(saved_total)} (-{pct_total:.1f}%)"
                else:
                    total_savings_str = f"Selesai: {successful_count} file berhasil dikonversi."

            progress_queue.put({
                "percent": 100,
                "status_text": f"Selesai! {successful_count}/{total_files} file berhasil dikonversi.",
                "total_savings_str": total_savings_str,
                "last_output_dir": last_out_dir,
                "log": f"[SELESAI] {successful_count} dari {total_files} berkas selesai diproses.",
                "done": True
            })

        finally:
            active_converter = None
            is_converting_lock.release()

    threading.Thread(target=_worker, daemon=True).start()
    return jsonify({"status": "started"})


# ── Server-Sent Events (SSE) Route ────────────────────────────────
@app.route("/api/progress")
def stream_progress():
    def _event_generator():
        while True:
            try:
                msg = progress_queue.get(timeout=20)
                yield f"data: {json.dumps(msg)}\n\n"
                if msg.get("done"):
                    break
            except queue.Empty:
                # Keep-alive heartbeat
                yield ": keep-alive\n\n"

    return Response(_event_generator(), mimetype="text/event-stream")


@app.route("/api/cancel", methods=["POST"])
def cancel_conversion():
    global active_converter
    active_cancel_event.set()
    if active_converter:
        try:
            active_converter.cancel()
        except Exception:
            pass
    return jsonify({"status": "cancelled"})

"""
Cypress MediaConverter - Command Line Interface (CLI)
Usage:
    # Audio mode:
    python convert_cli.py song.wav --preset music_balanced
    python convert_cli.py "D:/My Audio" -o "D:/My MP3s" --bitrate 128k

    # Video mode:
    python convert_cli.py video.webm --mode video --res 1080p --fps 30 -b 5000k
    python convert_cli.py clip.mkv --mode video --res 720p --custom-name stream
"""

import os
import sys
import argparse
from pathlib import Path
from typing import List

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from converter_engine import (
    MediaConverter,
    AUDIO_PRESETS,
    VIDEO_RESOLUTIONS,
    VIDEO_FPS_OPTIONS,
    SUPPORTED_EXTENSIONS,
    format_bytes,
    resolve_output_path
)


def print_banner():
    print("=" * 65)
    print("      CYPRESS MEDIACONVERTER (AUDIO & VIDEO TRANSCODER)")
    print("   High Clarity Audio (MP3) & Optimized Video (H.264 / HEVC)")
    print("=" * 65)


def collect_files(targets: List[str], recursive: bool = False) -> List[Path]:
    files = []
    for t in targets:
        p = Path(t)
        if not p.exists():
            print(f"[!] Target tidak ditemukan: {t}")
            continue
        if p.is_file():
            if p.suffix.lower() in SUPPORTED_EXTENSIONS:
                files.append(p)
            else:
                print(f"[!] Ekstensi tidak didukung: {p.name}")
        elif p.is_dir():
            pattern = "**/*" if recursive else "*"
            for item in p.glob(pattern):
                if item.is_file() and item.suffix.lower() in SUPPORTED_EXTENSIONS:
                    files.append(item)
    return files


def main():
    print_banner()
    parser = argparse.ArgumentParser(
        description="Konversi audio ke MP3 atau video (WebM, HEVC, MKV) ke MP4 dengan resolusi dan bitrate kustom."
    )
    parser.add_argument("inputs", nargs="+", help="File atau folder sumber yang akan dikonversi.")
    parser.add_argument("-m", "--mode", choices=["audio", "video"], default="audio", help="Mode konversi: audio atau video (default: audio).")
    parser.add_argument("-o", "--output", help="Folder tujuan untuk file hasil konversi.")

    # Video options
    parser.add_argument("--res", choices=["720p", "1080p", "4K", "Original"], default="1080p", help="Resolusi video target (default: 1080p).")
    parser.add_argument("--fps", choices=["30", "60", "Original"], default="30", help="Framerate video (default: 30).")
    parser.add_argument("--codec", choices=["h264", "hevc"], default="h264", help="Codec video: h264 atau hevc (default: h264).")
    parser.add_argument("--custom-name", default="", help="Nama awalan penomoran berurutan (misal: stream -> stream_1.mp4).")

    # Audio options
    parser.add_argument(
        "-p", "--preset",
        choices=list(AUDIO_PRESETS.keys()),
        default="music_balanced",
        help="Gunakan profil preset audio (default: music_balanced)."
    )
    parser.add_argument("-b", "--bitrate", help="Bitrate audio/video target (misal: 128k untuk audio atau 5000k untuk video).")
    parser.add_argument("--mono", action="store_true", help="Paksa audio menjadi Mono (menghemat 50%% ukuran file).")
    parser.add_argument("--stereo", action="store_true", help="Paksa audio menjadi Stereo.")
    parser.add_argument("--clarity", action="store_true", help="Aktifkan filter kejernihan vokal/speech clarity EQ.")
    parser.add_argument("--no-clarity", action="store_true", help="Matikan filter kejernihan.")
    parser.add_argument("--normalize", action="store_true", help="Aktifkan normalisasi volume suara EBU R128.")
    parser.add_argument("--no-normalize", action="store_true", help="Matikan normalisasi volume.")
    parser.add_argument("-r", "--recursive", action="store_true", help="Cari file dalam sub-folder secara rekursif.")

    args = parser.parse_args()

    files = collect_files(args.inputs, recursive=args.recursive)
    if not files:
        print("[!] Tidak ada file audio/video yang dapat dikonversi.")
        sys.exit(1)

    converter = MediaConverter()
    total_orig = 0
    total_new = 0
    success_count = 0
    failed_count = 0

    out_dir = Path(args.output) if args.output else None

    if args.mode == "video":
        print(f"\n[+] Konfigurasi Video:")
        print(f"    Resolusi     : {args.res}")
        print(f"    FPS          : {args.fps}")
        print(f"    Codec        : {'H.265 / HEVC' if args.codec == 'hevc' else 'H.264 (Universal MP4)'}")
        print(f"    Bitrate      : {args.bitrate or VIDEO_RESOLUTIONS.get(args.res, {}).get('default_bitrate', 'Auto')}")
        print(f"    Custom Name  : {args.custom_name or '[Nama Asli]'}")
        print(f"    Jumlah File  : {len(files)} file\n")
    else:
        cfg = AUDIO_PRESETS.get(args.preset, AUDIO_PRESETS["music_balanced"]).copy()
        if args.bitrate: cfg["bitrate"] = args.bitrate
        if args.mono: cfg["channels"] = 1
        elif args.stereo: cfg["channels"] = 2
        if args.clarity: cfg["clarity_eq"] = True
        elif args.no_clarity: cfg["clarity_eq"] = False
        if args.normalize: cfg["normalize"] = True
        elif args.no_normalize: cfg["normalize"] = False

        print(f"\n[+] Konfigurasi Audio:")
        print(f"    Preset       : {cfg.get('name', args.preset)}")
        print(f"    Bitrate      : {cfg['bitrate']}")
        print(f"    Channel      : {'Mono' if cfg.get('channels') == 1 else 'Stereo' if cfg.get('channels') == 2 else 'Original'}")
        print(f"    Kejernihan EQ: {'Ya' if cfg['clarity_eq'] else 'Tidak'}")
        print(f"    Normalisasi  : {'Ya' if cfg['normalize'] else 'Tidak'}")
        print(f"    Jumlah File  : {len(files)} file\n")

    for idx, f in enumerate(files, 1):
        print(f"[{idx}/{len(files)}] Memproses: {f.name} ({format_bytes(f.stat().st_size)})")

        target_ext = ".mp4" if args.mode == "video" else ".mp3"
        out_path = resolve_output_path(
            input_path=f,
            output_dir=out_dir,
            custom_name=args.custom_name if args.mode == "video" else "",
            index=idx,
            target_ext=target_ext
        )

        def on_progress(pct, msg):
            bar_len = 25
            filled = int(bar_len * (pct / 100.0))
            bar = "#" * filled + "-" * (bar_len - filled)
            sys.stdout.write(f"\r    [{bar}] {pct:5.1f}%  ")
            sys.stdout.flush()

        try:
            if args.mode == "video":
                video_codec_str = "H.265 / HEVC (Kompresi Hemat ~50%)" if args.codec == "hevc" else "H.264 (Universal MP4)"
                res = converter.convert_video(
                    input_path=str(f),
                    output_path=str(out_path),
                    resolution=args.res,
                    bitrate_preset=args.bitrate or VIDEO_RESOLUTIONS.get(args.res, {}).get("default_bitrate", "Auto"),
                    fps=args.fps,
                    codec=video_codec_str,
                    progress_callback=on_progress
                )
            else:
                res = converter.convert_audio(
                    input_path=str(f),
                    output_path=str(out_path),
                    bitrate=cfg["bitrate"],
                    channels=cfg.get("channels"),
                    sample_rate=cfg.get("sample_rate", 44100),
                    clarity_eq=cfg["clarity_eq"],
                    normalize=cfg["normalize"],
                    progress_callback=on_progress
                )
            print()
            print(f"    [OK] Selesai: -> {Path(res['output_file']).name} ({res['new_size_formatted']}) dalam {res['elapsed_seconds']} detik.")
            total_orig += res["original_size"]
            total_new += res["new_size"]
            success_count += 1
        except Exception as e:
            print()
            print(f"    [FAIL] Gagal: {e}")
            failed_count += 1

    print("\n" + "=" * 65)
    print("                    RINGKASAN KONVERSI")
    print("=" * 65)
    print(f"Berhasil Dikonversi : {success_count} file")
    if failed_count > 0:
        print(f"Gagal Dikonversi    : {failed_count} file")
    total_saved = total_orig - total_new
    saved_pct = ((total_saved / total_orig) * 100.0) if total_orig > 0 else 0.0
    print(f"Total Ukuran Asal   : {format_bytes(total_orig)}")
    print(f"Total Ukuran Hasil  : {format_bytes(total_new)}")
    print(f"Penghematan Ruang   : {format_bytes(abs(total_saved))} ({saved_pct:.1f}%)")
    print("=" * 65)


if __name__ == "__main__":
    main()

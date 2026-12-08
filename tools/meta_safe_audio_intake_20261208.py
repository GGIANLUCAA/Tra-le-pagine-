"""Offline intake of lawfully downloaded Meta audio. Never grants clearance.
Usage: python tools/meta_safe_audio_intake_20261208.py AUDIO --title TITLE --artist ARTIST
Writes a JSON intake record to stdout; no uploads, network, or audio modification.
"""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

def intake(path, title, artist):
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError("Missing or empty audio")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    probe = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path.resolve())],
        capture_output=True, text=True, check=True).stdout)
    streams = [s for s in probe.get("streams", []) if s.get("codec_type") == "audio"]
    if not streams:
        raise ValueError("No audio stream")
    duration = float(probe.get("format", {}).get("duration", 0))
    if not 0 < duration < float("inf"):
        raise ValueError("Invalid duration")
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(path.resolve()), "-map", "0:a:0", "-f", "null", "-"],
                   capture_output=True, check=True)
    return {
        "title": title, "artist": artist, "filename": path.name,
        "intake_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": digest.hexdigest(), "bytes": path.stat().st_size,
        "duration_seconds": duration, "codec": streams[0].get("codec_name"),
        "decode_check": "PASS", "catalog": "Meta Sound Collection (declared, unverified)",
        "track_url": None, "meta_track_id": None, "license_evidence": None,
        "territories_verified": False, "commercial_rights_verified": False,
        "listen_qa": None, "platform_preflight": None,
        "status": "ACQUIRED_RIGHTS_PENDING", "publication_allowed": False,
    }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--artist", required=True)
    args = parser.parse_args()
    if not args.title.strip() or not args.artist.strip():
        parser.error("Title and artist required")
    print(json.dumps(intake(args.audio, args.title.strip(), args.artist.strip()), ensure_ascii=False, indent=2))

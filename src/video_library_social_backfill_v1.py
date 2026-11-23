#!/usr/bin/env python3
"""Validate text-only recovery from an original GitHub production ZIP.

Never writes media or publishes content. Only exact-source, SHA-matched MP4
packages can donate their original post files to the existing private dossier.
"""
from __future__ import annotations
import hashlib
import io
import json
import pathlib
import re
import zipfile

VIDEO_EXT=(".mp4", ".m4v", ".mov")
PLATFORMS=("facebook", "instagram", "tiktok", "youtube")
MAX_ATTACHMENT=250_000
EXACT={f"POST_{p.upper()}.txt" for p in PLATFORMS}
BUNDLES={"SOCIAL_POSTS.json","SOCIAL_POSTS_4.json","SOCIAL_POSTS_4.txt"}
# Only pre-existing social-specific originals, never sources, scripts or QA.
VARIANT=re.compile(
    r"^(?:POST_(?:FACEBOOK|INSTAGRAM|TIKTOK|YOUTUBE)_[A-Za-z0-9_-]{1,55}"
    r"|[A-Za-z0-9_-]{1,95}_(?:POST|TESTO)_(?:FACEBOOK|INSTAGRAM|TIKTOK|YOUTUBE))\.txt$", re.I)
NAME=re.compile(r"^[A-Za-z0-9_(). -]{1,190}\.(?:mp4|m4v|mov)$", re.I)


class RecoveryBlocked(ValueError):
    """Fail closed: no source-byte association or publication permission proven."""


def sha256_file(archive, name):
    h=hashlib.sha256()
    with archive.open(name) as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def selected_attachment(name):
    base=pathlib.PurePosixPath(name).name
    return base in EXACT or base in BUNDLES or bool(VARIANT.fullmatch(base))


def is_same_video_name(member, key, size):
    name=pathlib.PurePosixPath(member).name
    if name==key:
        return True
    stem,ext=pathlib.PurePosixPath(name).stem,pathlib.PurePosixPath(name).suffix
    return key==f"{stem}__{size}{ext}"


def validate_bundle(video_key, sha256, byte_size, archive):
    """Return verified original text attachments; never an MP4 or inferred copy.

    sha256 is the claimed SHA stored by the original signed GitHub importer.
    Source SHA is independently computed from *this* package; R2 remote hash is
    not independently verified here (must not be represented otherwise).
    """
    if not NAME.fullmatch(video_key) or ".." in video_key:
        raise RecoveryBlocked("unsafe target key")
    if not re.fullmatch(r"[a-fA-F0-9]{64}",sha256 or "") or type(byte_size)!=int or byte_size<100_000:
        raise RecoveryBlocked("missing source SHA or file size")
    names=[i for i in archive.infolist() if not i.is_dir()]
    videos=[i for i in names if i.filename.lower().endswith(VIDEO_EXT)]
    matched=[i for i in videos if i.file_size==byte_size and is_same_video_name(i.filename,video_key,byte_size)]
    if len(matched)!=1:
        raise RecoveryBlocked("no unique matching MP4 member")
    if len(videos)!=1:
        raise RecoveryBlocked("multiple MP4 members, ambiguous social dossier")
    if sha256_file(archive,matched[0].filename)!=sha256.lower():
        raise RecoveryBlocked("source MP4 SHA256 mismatch")
    attachments={}
    for info in names:
        if not selected_attachment(info.filename):
            continue
        base=pathlib.PurePosixPath(info.filename).name
        if info.file_size<1 or info.file_size>MAX_ATTACHMENT:
            raise RecoveryBlocked("empty/oversize attachment: "+base)
        raw=archive.read(info)
        if base in attachments and attachments[base]!=raw:
            raise RecoveryBlocked("duplicate attachment basename with conflicting bytes")
        # Preserve raw original text; do not generate, infer or translate copy.
        if base.lower().endswith(".json") and base in BUNDLES:
            try:
                d=json.loads(raw)
            except (UnicodeError,json.JSONDecodeError) as e:
                raise RecoveryBlocked("invalid social JSON: "+base) from e
            if not isinstance(d,dict):
                raise RecoveryBlocked("social JSON not an object")
            if d.get("video_key") and d["video_key"] not in (video_key,pathlib.PurePosixPath(matched[0].filename).name):
                raise RecoveryBlocked("social JSON refers to another master")
        attachments[base]=raw
    return attachments


def audit_zip(zip_bytes, video_key, sha256, byte_size):
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        attachments=validate_bundle(video_key,sha256,byte_size,archive)
    return {
        "video_key":video_key,
        "source_sha256_verified_against_original_import_claim":True,
        "r2_sha256_independently_verified":False,
        "original_post_attachment_count":len(attachments),
        "attachments":[{"name":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
                       for name,raw in sorted(attachments.items())],
        "status":"READY_PRIVATE_TEXT_ATTACHMENT_ONLY" if attachments else "NO_ORIGINAL_TEXT_FOUND"
    }

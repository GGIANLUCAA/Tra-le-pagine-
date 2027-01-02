"""Offline validation of actual soundtrack evidence bundle."""
from pathlib import Path
from tools.meta_reels_worker_v3 import Hold,file_check

def verify_music_bundle(root,m):
    """Check exact source/stem/evidence bytes against owner-approved manifest.
    File identity is not proof of legal clearance or of audible mix identity.
    """
    from tools.meta_reels_gate_v3 import music_gate,SHA
    root=Path(root).resolve()
    errors=music_gate(m)
    if errors:raise Hold("MUSIC_HOLD:"+",".join(errors))
    for t in m["music_tracks"]:
        for name,sha in (("source_file","source_sha256"),("stem_file","stem_sha256"),
                         ("license_file","license_sha256")):
            rel=t.get(name)
            if not isinstance(rel,str) or not rel or Path(rel).is_absolute():
                raise Hold("MUSIC_EVIDENCE_FILE_REQUIRED")
            expected=t.get(sha)
            if not isinstance(expected,str) or not SHA.fullmatch(expected):raise Hold("MUSIC_EVIDENCE_HASH_REQUIRED")
            file=root/rel
            if file.is_symlink() or not file.resolve().is_relative_to(root) or not file.is_file():
                raise Hold("MUSIC_EVIDENCE_FILE_INVALID")
            file_check(file,expected)
    return True


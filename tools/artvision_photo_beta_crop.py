"""Offline crop prototype; does not select subjects or publish anything.
Requires Pillow. Input: JSON manifest with curator-selected source pixel boxes.
Run: python tools/artvision_photo_beta_crop.py manifest.json output-new-directory
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image, ImageCms, ImageOps

def sha(data):
    return hashlib.sha256(data).hexdigest()

def run(manifest_path, output):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    source = manifest["source"]
    rights = source["rights"]
    if not all(rights.get(key) is True for key in
               ("reproduction", "crop", "commercial", "target_platforms")):
        raise ValueError("HOLD_RIGHTS: missing explicit rights assertions")
    if not source.get("evidence") or not source.get("url"):
        raise ValueError("HOLD_RIGHTS: evidence or source URL missing")
    raw = (Path(manifest_path).parent / source["path"]).read_bytes()
    if sha(raw) != source["sha256"]:
        raise ValueError("Source checksum mismatch")
    with Image.open(io.BytesIO(raw)) as opened:
        if getattr(opened, "n_frames", 1) != 1:
            raise ValueError("Only single still-image sources supported")
        image = ImageOps.exif_transpose(opened)
        if image.mode not in ("RGB", "L", "CMYK"):
            raise ValueError("Unsupported source color mode")
        if image.info.get("icc_profile"):
            image = ImageCms.profileToProfile(
                image, ImageCms.ImageCmsProfile(io.BytesIO(image.info["icc_profile"])),
                ImageCms.createProfile("sRGB"), outputMode="RGB")
        elif image.mode in ("RGB", "L"):
            if source.get("unprofiled_srgb_confirmed") is not True:
                raise ValueError("Confirm source color space before export")
            image = image.convert("RGB")
        else:
            raise ValueError("CMYK requires embedded color profile")
        prepared = []
        boxes = set()
        crops = manifest["crops"]
        if not crops:
            raise ValueError("No curator-selected crops")
        for crop in crops:
            box = tuple(crop["box"])
            if len(box) != 4 or any(type(v) is not int for v in box):
                raise ValueError("Crop requires four integer pixel coordinates")
            x0, y0, x1, y1 = box
            if not (0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height):
                raise ValueError("Crop outside source")
            if box in boxes:
                raise ValueError("Duplicate crop")
            boxes.add(box)
            reason = crop.get("editorial_reason", "").strip()
            if not reason:
                raise ValueError("Missing curator rationale")
            if crop.get("kind") not in ("full", "detail"):
                raise ValueError("Crop kind must be full or detail")
            if crop["kind"] == "full" and box != (0, 0, image.width, image.height):
                raise ValueError("Full artwork must preserve all edges")
            result = image.crop(box)
            if min(result.size) < 600:
                raise ValueError("Crop lacks minimum native pixels for beta review")
            buffer = io.BytesIO()
            result.save(buffer, format="JPEG", quality=96, subsampling=0,
                        icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes())
            data = buffer.getvalue()
            prepared.append((data, {"box": list(box), "kind": crop["kind"],
                                    "editorial_reason": reason, "size": list(result.size),
                                    "sha256": sha(data)}))
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    report = {"policy_version": "0.1.0", "work_id": manifest["work_id"],
              "source_sha256": source["sha256"], "source_url": source["url"],
              "rights_evidence": source["evidence"], "source_size": list(image.size),
              "status": "PENDING_VISUAL_AND_RIGHTS_REVIEW", "publish_allowed": False,
              "images": []}
    for number, (data, record) in enumerate(prepared, 1):
        name = f"photo_{number:02d}.jpg"
        (output / name).write_bytes(data)
        record["file"] = name
        report["images"].append(record)
    (output / "manifest.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return report

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("output")
    args = parser.parse_args()
    print(json.dumps(run(args.manifest, args.output), ensure_ascii=False, indent=2))

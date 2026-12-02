"""Local-only candidate extractor; never publishes or approves an image."""
import argparse, hashlib, json, math, os, re
from pathlib import Path
import cv2
import numpy as np


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def phash(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    dct = cv2.dct(cv2.resize(gray, (32, 32)).astype(np.float32))[:8, :8].ravel()[1:]
    return sum(int(x > np.median(dct)) << i for i, x in enumerate(dct))


def metrics(image):
    h, w = image.shape[:2]
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    small = cv2.resize(gray, (480, max(1, round(h*480/w))), interpolation=cv2.INTER_AREA)
    return {'width': w, 'height': h, 'sharpness': float(cv2.Laplacian(small, cv2.CV_64F).var()),
            'contrast': float(small.std()), 'dark_fraction': float((small < 12).mean())}


def shortlist(video, out, artwork, expected_sha, limit=8):
    if not re.fullmatch(r'[0-9a-f]{64}', expected_sha) or digest(video) != expected_sha:
        raise ValueError('SOURCE_SHA_MISMATCH')
    if not artwork.strip() or not 1 <= limit <= 8:
        raise ValueError('INVALID_PARAMETERS')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if not cap.isOpened() or not math.isfinite(fps) or fps <= 0 or frames <= 0:
        cap.release(); raise ValueError('VIDEO_UNREADABLE')
    candidates = []
    sampled = 0
    try:
        # Bounded deterministic sampling, at most 180 evenly spaced positions.
        step = max(1, round(fps), math.ceil(frames/180))
        for idx in range(0, frames, step):
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, im = cap.read()
            if not ok: continue
            sampled += 1
            m = metrics(im)
            if min(m['width'], m['height']) < 480 or m['dark_fraction'] > .97 or m['contrast'] < 4: continue
            pos = int(cap.get(cv2.CAP_PROP_POS_FRAMES))-1
            if pos < 0: continue
            score = math.log1p(m['sharpness']) + .015*m['contrast']
            candidates.append((score, pos, phash(im), m))
        chosen = []
        for score, idx, hsh, m in sorted(candidates, reverse=True, key=lambda x:x[0]):
            if any((hsh ^ x['hash']).bit_count() <= 7 for x in chosen): continue
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, im = cap.read()
            if not ok or int(cap.get(cv2.CAP_PROP_POS_FRAMES))-1 != idx or phash(im) != hsh: continue
            file = out / f'frame_{idx:07d}.jpg'
            if not cv2.imwrite(str(file), im, [cv2.IMWRITE_JPEG_QUALITY, 96]): raise IOError('JPEG_WRITE_FAILED')
            chosen.append({'file':file.name,'frame':idx,'estimated_seconds':idx/fps,'hash':hsh,'sha256':digest(file),'metrics':m,'technical_rank':score,'status':'HOLD_VISUAL_RIGHTS_REVIEW'})
            if len(chosen) >= limit: break
    finally:
        cap.release()
    result = {'schema':'image-studio-extraction-v1','artwork_id':artwork,'source_sha256':expected_sha,'fps':fps,'timestamp_kind':'nominal_frame_index_not_pts','sampled':sampled,'candidates':chosen,'approved':0,'publish_enabled':False,'limitations':['Technical ranking only; text, AI artifacts, colors, rights, fidelity and artistic value require review.','Sampling does not yet include scene-boundary detection.']}
    (out/'manifest.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


if __name__ == '__main__':
    p=argparse.ArgumentParser(); p.add_argument('video',type=Path); p.add_argument('out',type=Path); p.add_argument('--artwork',required=True); p.add_argument('--sha256',required=True); p.add_argument('--limit',type=int,default=8)
    a=p.parse_args(); print(json.dumps(shortlist(a.video,a.out,a.artwork,a.sha256,a.limit)))

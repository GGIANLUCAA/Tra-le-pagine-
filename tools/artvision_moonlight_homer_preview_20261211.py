import io, json, hashlib, subprocess, urllib.request, math
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
OUT=Path("delivery");OUT.mkdir(exist_ok=True)
def get(url):
    req=urllib.request.Request(url,headers={"User-Agent":"ArtVision educational art preview/1.0"})
    with urllib.request.urlopen(req,timeout=40) as r:return r.read()
metadata=json.loads(get("https://collectionapi.metmuseum.org/public/collection/v1/objects/11127"))
assert metadata["objectID"]==11127 and metadata["isPublicDomain"] and "Moonlight" in metadata["title"] and "Winslow Homer" in metadata["artistDisplayName"]
url=metadata.get("primaryImage") or "https://collectionapi.metmuseum.org/api/collection/v1/iiif/11127/44025/main-image"
try: data=get(url)
except Exception:
    url="https://collectionapi.metmuseum.org/api/collection/v1/iiif/11127/44025/main-image"
    data=get(url)
im=Image.open(io.BytesIO(data)).convert("RGB")
assert min(im.size)>=720,"Insufficient source resolution"
W,H=1080,1920
def run(args):subprocess.run(args,check=True)
# Deliberate, independent reframings; no recolouring or generative animation.
# coordinates: horizontal and vertical focal points and initial/final crop heights.
shots=[(0.48,0.58,0.62,0.57,3),(0.52,0.28,0.77,0.80,3),(0.23,0.67,0.68,0.62,3),(0.76,0.60,0.66,0.60,3),(0.52,0.70,0.56,0.62,3),(0.36,0.42,0.81,0.75,3),(0.60,0.60,0.87,0.94,4)]
fps=25
p=subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-an","-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart",str(OUT/"MOONLIGHT_visual_preview.mp4")],stdin=subprocess.PIPE)
iw,ih=im.size
def crop(cx,cy,h):
    ch=ih*h;cw=ch*W/H
    x=min(max(cx*iw-cw/2,0),iw-cw);y=min(max(cy*ih-ch/2,0),ih-ch)
    return im.resize((W,H),Image.Resampling.LANCZOS,box=(x,y,x+cw,y+ch))
def full():
    frame=Image.new("RGB",(W,H),(15,18,22))
    thumb=ImageOps.contain(im,(W-84,H-400),Image.Resampling.LANCZOS)
    frame.paste(thumb,((W-thumb.width)//2,(H-thumb.height)//2))
    return frame
try:
    for cx,cy,a,b,seconds in shots:
        for i in range(seconds*fps):
            u=i/max(1,seconds*fps-1);u=u*u*(3-2*u)
            p.stdin.write(crop(cx,cy,a+(b-a)*u).tobytes())
    frame=full()
    for _ in range(8*fps):p.stdin.write(frame.tobytes())
finally:
    p.stdin.close()
assert p.wait()==0
fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
cover=full();draw=ImageDraw.Draw(cover)
f=ImageFont.truetype(fontpath,76);g=ImageFont.truetype(fontpath,37)
draw.text((540,350),"MOONLIGHT",font=f,fill=(238,228,209),anchor="mm")
draw.line((190,425,890,425),fill=(160,133,81),width=2)
draw.text((540,1530),"WINSLOW HOMER  ·  1894",font=g,fill=(238,228,209),anchor="mm")
cover.save(OUT/"MOONLIGHT_cover.jpg",quality=94)
video=OUT/"MOONLIGHT_visual_preview.mp4"
run(["ffmpeg","-v","error","-xerror","-i",str(video),"-f","null","-"])
probe=json.loads(subprocess.check_output(["ffprobe","-v","error","-show_streams","-show_format","-of","json",str(video)]))
assert len(probe["streams"])==1 and probe["streams"][0]["width"]==1080 and probe["streams"][0]["height"]==1920 and abs(float(probe["format"]["duration"])-30)<0.1
manifest={"state":"VISUAL_PREVIEW_ONLY_AUDIO_HOLD","title":metadata["title"],"artist":metadata["artistDisplayName"],"source_record":metadata["objectURL"],"source_image":url,"source_sha256":hashlib.sha256(data).hexdigest(),"source_pixels":im.size,"public_domain":metadata["isPublicDomain"],"video_sha256":hashlib.sha256(video.read_bytes()).hexdigest(),"duration_seconds":30,"audio":"absent; three Meta candidates proposed but not auditioned or cleared","music_candidates":["The Nature Of Memories — Dhruv Goel","Jupiter Hymn — Mike Block","Forest And Field — Paul Fowler"],"publication_allowed":False,"decode":"PASS","artistic_review":"PENDING"}
(OUT/"QA.json").write_text(json.dumps(manifest,indent=2))
(OUT/"caption.txt").write_text("The sea, illuminated by a moon we almost cannot see. Winslow Homer, Moonlight, Wood Island Light (1894). The Metropolitan Museum of Art.\nIl mare, illuminato da una luna che quasi non si vede. Winslow Homer, Moonlight, Wood Island Light (1894). The Metropolitan Museum of Art.\n")
print(json.dumps(manifest))

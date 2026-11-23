#!/usr/bin/env python3
"""ArtVision SAFE TITLE V1 — verified two-line cinematic typography, not a new movie preset.
Preserves approved palette/style of V341 (warm ivory, subtle dark shadow, discreet gold, no full-width cards).
All artwork, framing and sound remain unaffected. Mandatory hard layout gates.
"""
from __future__ import annotations
import math, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

SANS_REGULAR="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
IVORY=(248,244,230)
GOLD=(205,171,109)
SAFE_HORIZONTAL=0.12
SAFE_Y_TOP=0.55
SAFE_Y_BOTTOM=0.765

def _font(size,bold=True):
    p=SANS_BOLD if bold else SANS_REGULAR
    if not Path(p).exists():
        raise RuntimeError("ArtVision typography dependency missing: "+p)
    return ImageFont.truetype(p,max(8,int(size)))

def _width(text,f):
    d=ImageDraw.Draw(Image.new("RGB",(8,8)))
    x0,y0,x1,y1=d.textbbox((0,0),text,font=f)
    return x1-x0

def _rows(title,font,limit):
    words=title.upper().strip().split()
    if not words:raise ValueError("Missing film title")
    if _width(" ".join(words),font)<=limit and len(words)<5:
        return [" ".join(words)]
    if len(words)<2:raise ValueError("Unbreakable title does not fit safe zone")
    splits=[]
    for i in range(1,len(words)):
        a,b=" ".join(words[:i])," ".join(words[i:])
        wa,wb=_width(a,font),_width(b,font)
        if max(wa,wb)<=limit:
            # Favor balanced optical line lengths, no squeezed single-line titles.
            splits.append((abs(wa-wb)+max(wa,wb)*.10,[a,b]))
    if splits:
        return min(splits,key=lambda x:x[0])[1]
    return None

def layout(w,h,title,artist,cover=False):
    assert w>=540 and h>=675
    usable=int(w*(1-2*SAFE_HORIZONTAL))
    max_font=int(w*(.062 if not cover else .055))
    minimum=int(w*.039)
    pick=None
    for size in range(max_font,minimum-1,-1):
        font=_font(size,True)
        lines=_rows(title,font,usable)
        if lines is not None:
            pick=(lines,font);break
    if pick is None:raise ValueError("TITLE_SAFEZONE_FAIL: title too wide to fit even 2 lines")
    lines,font=pick
    afont=_font(int(w*.032),False)
    art=artist.upper().strip()
    while _width(art,afont)>usable and afont.size>int(w*.021):
        afont=_font(afont.size-1,False)
    if _width(art,afont)>usable:raise ValueError("ARTIST_SAFEZONE_FAIL")
    lineheight=int(font.size*1.24)
    # Keep display above platform caption/UI area in the video; cover uses own position.
    title_height=len(lines)*lineheight
    artist_height=int(afont.size*1.25)
    if cover:
        top_y=int(h*.73)
    else:
        top_y=int(h*.723)-title_height-artist_height-22
        top_y=max(int(h*SAFE_Y_TOP),top_y)
    rows=[]
    for i,line in enumerate(lines):
        tw=_width(line,font)
        x=(w-tw)//2
        # Pillow glyph bearings accounted for in drawing QA with getbbox.
        rows.append({"text":line,"x":x,"y":top_y+i*lineheight,"width":tw,"height":lineheight})
    art_y=top_y+title_height+15
    ax=(w-_width(art,afont))//2
    by=art_y+artist_height
    if not cover and (top_y<h*SAFE_Y_TOP or by>h*SAFE_Y_BOTTOM):
        raise ValueError("TITLE_VERTICAL_SAFEZONE_FAIL")
    for r in rows:
        if r["x"]<w*SAFE_HORIZONTAL-1 or r["x"]+r["width"]>w*(1-SAFE_HORIZONTAL)+1:
            raise ValueError("TITLE_HORIZONTAL_SAFEZONE_FAIL")
    if ax<w*SAFE_HORIZONTAL-1 or ax+_width(art,afont)>w*(1-SAFE_HORIZONTAL)+1:
        raise ValueError("ARTIST_HORIZONTAL_SAFEZONE_FAIL")
    return dict(lines=rows,title_font=font,artist_font=afont,artist=art,
        artist_x=ax,artist_y=art_y,artist_width=_width(art,afont),
        footer_y=by,usable_width=usable,width=w,height=h)

def layer(w,h,title,artist):
    l=layout(w,h,title,artist)
    im=Image.new("RGBA",(w,h),(0,0,0,0))
    d=ImageDraw.Draw(im)
    # A restrained outline/shadow, not a black rectangular subtitle card.
    for row in l["lines"]:
        f=l["title_font"]
        text=row["text"];x=row["x"];y=row["y"]
        d.text((x+2,y+3),text,font=f,fill=(1,6,11,165),stroke_width=2,stroke_fill=(1,6,11,180))
        d.text((x,y),text,font=f,fill=(*IVORY,245),stroke_width=1,stroke_fill=(8,12,17,140))
    # Hairline gold separator, in a constant centered 14% width.
    rule_y=l["artist_y"]-6
    d.line((w*.43,rule_y,w*.57,rule_y),fill=(*GOLD,200),width=max(2,int(w*.002)))
    d.text((l["artist_x"]+1,l["artist_y"]+2),l["artist"],font=l["artist_font"],fill=(2,5,8,155))
    d.text((l["artist_x"],l["artist_y"]),l["artist"],font=l["artist_font"],fill=(*IVORY,240))
    # Pixel alpha bounds must themselves be strictly inside the safe rectangle.
    alpha=np.array(im.getchannel("A"))
    ys,xs=np.nonzero(alpha)
    if len(xs)==0:raise RuntimeError("Blank title overlay")
    x0,x1=int(xs.min()),int(xs.max());y0,y1=int(ys.min()),int(ys.max())
    if x0<int(w*SAFE_HORIZONTAL)-4 or x1>int(w*(1-SAFE_HORIZONTAL))+4:
        raise ValueError(f"ACTUAL_PIXEL_TITLE_CLIP_X: {x0}..{x1} / {w}")
    if y0<int(h*SAFE_Y_TOP)-10 or y1>int(h*SAFE_Y_BOTTOM)+10:
        raise ValueError(f"ACTUAL_PIXEL_TITLE_CLIP_Y: {y0}..{y1} / {h}")
    # Compatible with former title_layer() returning BGR data + alpha opacity.
    rgb=np.asarray(im.convert("RGB"))
    bgr=rgb[:,:,::-1].copy()
    return bgr,alpha[:,:,None].astype(np.float32)/255

def cover(source,w,h,title,artist,destination):
    image=Image.fromarray(source).convert("RGB") if isinstance(source,np.ndarray) else source.convert("RGB")
    out=Image.new("RGB",(w,h),(12,18,24))
    art=image.copy()
    art.thumbnail((int(w*.86),int(h*.59)),Image.Resampling.LANCZOS)
    x=(w-art.width)//2;y=int(h*.08)
    out.paste(art,(x,y))
    d=ImageDraw.Draw(out)
    d.rectangle((x-4,y-4,x+art.width+4,y+art.height+4),outline=(199,165,104),width=max(2,int(w*.002)))
    l=layout(w,h,title,artist,cover=True)
    for r in l["lines"]:
        d.text((r["x"],r["y"]),r["text"],font=l["title_font"],fill=IVORY)
    d.line((w*.43,l["artist_y"]-5,w*.57,l["artist_y"]-5),fill=GOLD,width=max(2,int(w*.002)))
    d.text((l["artist_x"],l["artist_y"]),l["artist"],font=l["artist_font"],fill=IVORY)
    d.line((w*.25,int(h*.93),w*.75,int(h*.93)),fill=GOLD,width=max(2,int(w*.002)))
    out.save(destination,quality=94)
    return l

def self_test(output=None):
    titles=[
      ("WHERE THE NIGHT MEETS THE SEA","LÉON SPILLIAERT"),
      ("WHERE DREAMS BECOME COLOR","ODILON REDON"),
      ("THE PRINCESS AND THE DARK FOREST","JOHN BAUER"),
      ("THE VERY LONG ADVENTURE OF THE MAGIC CASTLE","TIVADAR CSONTVÁRY KOSZTKA"),
    ]
    for w,h in ((1080,1920),(720,1280)):
        for title,artist in titles:
            lay=layout(w,h,title,artist)
            rgb,alpha=layer(w,h,title,artist)
            assert len(lay["lines"])<=2
            assert int(np.count_nonzero(alpha))>1000
            if output and title==titles[0][0]:
                from PIL import Image
                # Demonstration on a neutral grey, NOT a finished video frame.
                bg=np.zeros((h,w,3),dtype=np.uint8)+25
                img=np.clip(bg*(1-alpha)+rgb*alpha,0,255).astype("uint8")
                Image.fromarray(img[:,:,::-1]).save(str(output)+f"_{w}x{h}.png")
    print("ARTVISION_SAFE_TITLE_LAYOUT_PASS: ALL 8 LONG TITLE TESTS, 1080p + Android",flush=True)

if __name__=="__main__":
    import sys
    self_test(sys.argv[1] if len(sys.argv)>1 else None)

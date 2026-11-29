#!/usr/bin/env python3
"""Paired decoded-frame title QA. Diagnostic only: no semantic or rights approval.
Requires a clean reference of the SAME frame without title, and expected RGBA layer.
Use lossless matched clean reference; compressed scene noise may require review.
"""
import argparse, hashlib, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def bbox(mask):
    y,x=np.nonzero(mask)
    return [int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)] if len(x) else None

def in_bounds(b,w,h):
    return b is not None and .12*w<=b[0]<b[2]<=.88*w and .55*h<=b[1]<b[3]<=.765*h

def check(clean,actual,layer,threshold=28):
    clean=np.asarray(clean.convert('RGB'),dtype=np.int16)
    actual=np.asarray(actual.convert('RGB'),dtype=np.int16)
    layer=np.asarray(layer.convert('RGBA'),dtype=np.int16)
    if clean.shape!=actual.shape or layer.shape[:2]!=clean.shape[:2]:
        return {'status':'FAIL','reasons':['DIMENSION_MISMATCH']}
    h,w=clean.shape[:2]; a=layer[:,:,3:4]/255.0
    expected=clean*(1-a)+layer[:,:,:3]*a
    expected_visible=np.max(np.abs(expected-clean),axis=2)>=threshold
    observed=np.max(np.abs(actual-clean),axis=2)>=threshold
    full_alpha=layer[:,:,3]>0
    eb,ob,ab=bbox(expected_visible),bbox(observed),bbox(full_alpha)
    intersection=int(np.count_nonzero(expected_visible & observed))
    n=int(np.count_nonzero(expected_visible)); m=int(np.count_nonzero(observed))
    recall=intersection/max(1,n)
    # Compression can make faint shadow pixels visible. Allow a 1px halo of the intended alpha support, not arbitrary title movement.
    allowed=np.asarray(Image.fromarray(full_alpha.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(3)))>0
    precision=int(np.count_nonzero(allowed & observed))/max(1,m)
    # Bounding box of all intended alpha includes even low-opacity shadows.
    reasons=[]
    if n<20:reasons.append('EXPECTED_TITLE_NOT_VISIBLE')
    if not in_bounds(ab,w,h):reasons.append('EXPECTED_LAYER_OUTSIDE_V356')
    if not in_bounds(ob,w,h):reasons.append('DECODED_VISIBLE_PIXELS_OUTSIDE_V356_OR_ABSENT')
    if recall<.90:reasons.append('EXPECTED_VISIBLE_PIXELS_MISSING')
    if precision<.90:reasons.append('UNEXPECTED_VISIBLE_DIFFERENCES')
    return {'status':'FAIL' if reasons else 'PASS_PAIRED_FRAME_ONLY','reasons':reasons,'size':[w,h],'expected_alpha_bbox':ab,'expected_visible_bbox':eb,'decoded_visible_bbox':ob,'recall':round(recall,4),'precision':round(precision,4),'threshold':threshold,'artistically_approved':False,'publication_authorized':False,'limits':'Matched clean reference required; does not identify words, judge design, certify full shadow visibility or replace human frame review.'}

def test():
    # Neutral original test backgrounds and text, actual encoded/decode MP4 per fixture.
    rows=[]
    with tempfile.TemporaryDirectory() as d:
        d=Path(d); w,h=720,1280
        clean=Image.new('RGB',(w,h),(28,31,34))
        font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34)
        def layer_at(x,y):
            im=Image.new('RGBA',(w,h)); draw=ImageDraw.Draw(im)
            draw.text((x+2,y+3),'TITLE QA TEST',font=font,fill=(0,0,0,180),stroke_width=2)
            draw.text((x,y),'TITLE QA TEST',font=font,fill=(246,242,228,255))
            return im
        safe=layer_at(205,770); outside=layer_at(15,770); low=layer_at(205,1050)
        for name,expected,actual,ok in [('safe',safe,safe,True),('missing',safe,Image.new('RGBA',(w,h)),False),('shifted',safe,layer_at(245,790),False),('outside',outside,outside,False),('low',low,low,False),('clipped',safe,layer_at(-100,770),False)]:
            frame=Image.alpha_composite(clean.convert('RGBA'),actual).convert('RGB'); png=d/(name+'.png'); video=d/(name+'.mp4'); dec=d/(name+'-decoded.png'); frame.save(png)
            subprocess.run(['ffmpeg','-v','error','-y','-loop','1','-i',str(png),'-t','0.5','-r','10','-c:v','libx264','-pix_fmt','yuv420p','-crf','18','-threads','1',str(video)],check=True)
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),'-frames:v','1',str(dec)],check=True)
            r=check(clean,Image.open(dec),expected); r.update(fixture=name,expected_pass=ok,mp4_sha256=digest(video))
            assert (r['status']=='PASS_PAIRED_FRAME_ONLY')==ok,(name,r)
            rows.append(r)
    return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('--self-test',action='store_true');p.add_argument('--clean');p.add_argument('--actual');p.add_argument('--layer');p.add_argument('--output');a=p.parse_args()
    if a.self_test:
        rows=test();r={'fixtures':rows,'passed':len(rows),'total':len(rows),'test_only':True,'render_authorized':False};print('RENDERED_TITLE_GATE_TESTS_PASS',len(rows))
    else:
        if not all((a.clean,a.actual,a.layer)):p.error('clean, actual and layer required')
        r=check(Image.open(a.clean),Image.open(a.actual),Image.open(a.layer));r['sha256']={k:digest(getattr(a,k)) for k in ('clean','actual','layer')}
    if a.output:Path(a.output).write_text(json.dumps(r,indent=2)+'\n')
    print(json.dumps(r,indent=2));return 2 if r.get('status')=='FAIL' else 0
if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""Curated artist portraits from local, hash-locked sources. Offline renderer.

A plan supplies artist, source attribution, per-shot purpose/framing/timing and
licensed music. No search, AI generation, queue, publication or 4x1 modification.
Camera movement over a still is never described as animated people.
"""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path
import re
import subprocess
import tempfile
from PIL import Image, ImageOps, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from artvision_delivery_v55 import filehash
from narrative_variation_v38 import ensure_materialized
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from artvision_title_safe_v1 import layer as safe_title_layer, cover as safe_cover

W,H,FPS=720,1280,30
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
SANS='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'


def run(args):
    return subprocess.run(args,check=True,capture_output=True,timeout=180)


def local_asset(root,entry,licenses=('CC0','PDM','PUBLIC DOMAIN','CC BY 4.0')):
    name=entry.get('file'); expected=entry.get('sha256')
    if not isinstance(name,str) or not name or Path(name).is_absolute() or '..' in Path(name).parts:
        raise ValueError('Source must be an explicit relative local file')
    path=Path(root).absolute()/name
    if any(p.is_symlink() for p in (path,*path.parents)) or not path.is_file():
        raise ValueError('Missing source or symbolic link')
    if not isinstance(expected,str) or not re.fullmatch('[0-9a-f]{64}',expected) or filehash(path)!=expected:
        raise ValueError('Source SHA mismatch')
    if not all(isinstance(entry.get(k),str) and entry[k].strip() for k in ('creator','license','source_url')):
        raise ValueError('Source attribution/license documentation required')
    if entry['license'] not in licenses:
        raise ValueError('Source license requires independent review')
    if not entry['source_url'].startswith('https://'):
        raise ValueError('Source reference required; renderer does not download it')
    return path


def font_file(plan,assets_dir):
    spec=plan.get('typography')
    if spec is None:return FONT
    if not isinstance(spec,dict):raise ValueError('Typography requires a local licensed font record')
    path=local_asset(assets_dir,spec,licenses=('OFL-1.1',))
    ImageFont.truetype(str(path),40)
    return str(path)


def validate(plan,assets_dir):
    if plan.get('schema')!='artist-portrait-v1' or not isinstance(plan.get('artist'),str) or not plan['artist'].strip():
        raise ValueError('Artist portrait plan and artist required')
    if plan.get('narrated',False) is not False or plan.get('voice') or plan.get('narration'):
        raise ValueError('This music-led renderer cannot silently discard requested narration')
    ensure_materialized(plan)
    font=font_file(plan,assets_dir)
    if not re.fullmatch('[a-z0-9_-]{3,60}',str(plan.get('id',''))):
        raise ValueError('Short ASCII plan id required')
    entries=plan.get('assets');shots=plan.get('shots')
    if not isinstance(entries,list) or not entries or not isinstance(shots,list) or not 1<=len(shots)<=60:
        raise ValueError('Explicit sources and curated shots required')
    assets={}
    for entry in entries:
        if not isinstance(entry,dict) or not isinstance(entry.get('id'),str) or entry['id'] in assets:
            raise ValueError('Unique source IDs required')
        path=local_asset(assets_dir,entry)
        if entry.get('role')=='portrait':
            if entry.get('depicts_artist')!=plan['artist']:
                raise ValueError('Portrait subject must be documented separately from its creator')
        elif entry.get('role')!='artwork' or entry.get('creator')!=plan['artist']:
            raise ValueError('Artwork creator differs from requested artist')
        with Image.open(path) as image:
            if min(image.size)<500:raise ValueError('Source image too small for this renderer')
            image.verify()
        assets[entry['id']]=path
    total=0
    for shot in shots:
        pan_settings(shot)
        if shot.get('asset_id') not in assets or not isinstance(shot.get('purpose'),str) or not shot['purpose'].strip():
            raise ValueError('Each shot requires its source and narrative purpose')
        n=shot.get('frames')
        if type(n) is not int or n<2:raise ValueError('Explicit frame duration required')
        text_fades(shot)
        for key in ('zoom_start','zoom_end'):
            z=shot.get(key,1)
            if type(z) not in (float,int) or not math.isfinite(z) or not 1<=z<=1.035:
                raise ValueError('Camera scale outside conservative local range')
        box=shot.get('crop',[0,0,1,1])
        if (not isinstance(box,list) or len(box)!=4 or
            any(type(x) not in (int,float) or not math.isfinite(x) for x in box) or
            not (0<=box[0]<box[2]<=1 and 0<=box[1]<box[3]<=1)):
            raise ValueError('Invalid source framing')
        if not isinstance(shot.get('caption'),str) or len(shot['caption'])>180 or len(str(shot.get('subtitle','')))>180:
            raise ValueError('Short curated display labels required')
        if shot.get('layout','gallery') not in ('gallery','immersive','reveal_full','whole_artwork'):
            raise ValueError('Unknown framing layout')
        if shot.get('text_style','gallery') not in ('gallery','none','cinematic_light','cinematic_dark','editorial_light','editorial_dark'):
            raise ValueError('Unknown text style')
        if 'matte_color' in shot and not re.fullmatch(r'#[0-9a-fA-F]{6}',str(shot['matte_color'])):
            raise ValueError('Matte must be an explicit uniform RGB color')
        labels(shot,font)
        if shot.get('safe_title'):
            safe_title_layer(W,H,shot['safe_title']['title'],shot['safe_title']['artist'])
            start=shot['safe_title'].get('start_s',0)
            if type(start) not in (int,float) or not math.isfinite(start) or not 0<=start<shot['frames']/FPS:
                raise ValueError('Safe title start outside shot')
        if shot.get('layout')=='reveal_full':reveal_geometry(assets[shot['asset_id']],shot)
        total+=n
    if total>180*FPS:raise ValueError('Local preview resource cap exceeded')
    music=local_asset(assets_dir,plan.get('music',{}))
    duration=json.loads(run(['ffprobe','-v','error','-show_entries','format=duration','-of','json',str(music)]).stdout)
    music_timing(plan,total,float(duration['format']['duration']))
    labels(cover_shot(plan),font)
    return assets,music,total


def music_timing(plan,count,available):
    duration=count/FPS
    track=plan['music']
    start=track.get('excerpt_start_s',0)
    fade_in=track.get('fade_in_s',min(.25,duration/4))
    fade_out=track.get('fade_out_s',min(.7,duration/4))
    if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in (start,fade_in,fade_out)):
        raise ValueError('Music excerpt and fades must be finite nonnegative seconds')
    if start+duration>available+.001:
        raise ValueError('Music excerpt outside the actual recording')
    if fade_in+fade_out>duration:
        raise ValueError('Music fades exceed the excerpt duration')
    return start,fade_in,fade_out


def cover_shot(plan):
    spec=plan.get('cover')
    if spec is None:return plan['shots'][0]
    if not isinstance(spec,dict):raise ValueError('Invalid cover recipe')
    index=spec.get('shot_index')
    if type(index) is not int or not 0<=index<len(plan['shots']):
        raise ValueError('Cover must use an actual shot in this film')
    allowed={'shot_index','caption','subtitle','text_style','caption_size'}
    if set(spec)-allowed:raise ValueError('Unrecognized cover override')
    shot=dict(plan['shots'][index]);shot.update({k:v for k,v in spec.items() if k!='shot_index'})
    if shot.get('text_style','gallery') not in ('gallery','none','cinematic_light','cinematic_dark','editorial_light','editorial_dark'):
        raise ValueError('Unknown cover text style')
    return shot


def plate(path,shot):
    with Image.open(path) as image:
        art=ImageOps.exif_transpose(image).convert('RGB')
        box=shot.get('crop',[0,0,1,1])
        art=art.crop(tuple(round(box[i]*(art.width if i%2==0 else art.height)) for i in range(4)))
        if min(art.size)<300:raise ValueError('Detail crop too small; choose a better source')
        if shot.get('layout') in ('reveal_full','whole_artwork'):
            fitted=ImageOps.contain(art,(W*4,H*4),Image.Resampling.LANCZOS)
            canvas=ImageOps.fit(art,(W*4,H*4),Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(70))
            canvas=ImageEnhance.Brightness(canvas).enhance(.35)
            canvas.paste(fitted,((W*4-fitted.width)//2,(H*4-fitted.height)//2))
            return canvas
        if pan_settings(shot) is not None:
            width=round(art.width*(H*2)/art.height)
            if width<=W*2:raise ValueError('Horizontal pan requires a wider authentic source crop')
            return art.resize((width,H*2),Image.Resampling.LANCZOS)
        if shot.get('layout')=='immersive':
            return ImageOps.fit(art,(W*2,H*2),Image.Resampling.LANCZOS)
        fitted=ImageOps.contain(art,(1296,2000),Image.Resampling.LANCZOS)
    canvas=Image.new('RGB',(W*2,H*2),shot.get('matte_color',(235,231,223)))
    canvas.paste(fitted,((W*2-fitted.width)//2,96+(2000-fitted.height)//2))
    return canvas


def reveal_geometry(path,shot):
    box=shot.get('reveal_from');duration=shot.get('reveal_frames')
    if (not isinstance(box,list) or len(box)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) for v in box)
        or not 0<=box[0]<box[2]<=1 or not 0<=box[1]<box[3]<=1
        or type(duration) is not int or not 2<=duration<=shot['frames'] or shot.get('crop',[0,0,1,1])!=[0,0,1,1]):
        raise ValueError('Invalid continuous whole-artwork reveal')
    with Image.open(path) as image:
        scale=min(W*4/image.width,H*4/image.height);fw=round(image.width*scale);fh=round(image.height*scale)
    rw=fw*(box[2]-box[0]);rh=fh*(box[3]-box[1])
    if abs((rw/rh)/(W/H)-1)>.025:raise ValueError('Reveal start must match portrait viewport without distortion')
    z=min(W*4/rw,H*4/rh)
    cx=((W*4-fw)/2+fw*(box[0]+box[2])/2)/(W*4)
    cy=((H*4-fh)/2+fh*(box[1]+box[3])/2)/(H*4)
    return z,cx,cy


def pan_settings(shot):
    if 'pan' not in shot:return None
    pan=shot['pan']
    if (not isinstance(pan,dict) or set(pan)!={'start','end'} or
        any(type(pan[k]) not in (int,float) or not math.isfinite(pan[k]) or not 0<=pan[k]<=1 for k in ('start','end'))):
        raise ValueError('Pan requires finite normalized start/end positions')
    if shot.get('layout')!='immersive' or any(shot.get(k,1)!=1 for k in ('zoom_start','zoom_end')):
        raise ValueError('Source-preserving pan requires immersive layout and no simultaneous zoom')
    return pan


def labels(shot,font_path=FONT):
    if shot.get('text_style')=='none':return '',28
    large=shot.get('intro') is True
    cinema=shot.get('text_style','gallery').startswith(('cinematic_','editorial_'))
    size=shot.get('caption_size',58) if cinema else (44 if large else 28)
    if type(size) is not int or not 24<=size<=90:raise ValueError('Invalid caption type size')
    font=ImageFont.truetype(str(font_path),size)
    lines=[]
    caption=shot.get('caption')
    if not isinstance(caption,str) or len(caption)>180:raise ValueError('Invalid caption')
    for paragraph in caption.splitlines():
        line=''
        for word in paragraph.split():
            if font.getlength(word)>W-80:raise ValueError('Caption word exceeds layout width')
            if line and font.getlength(line+' '+word)>W-80:
                lines.append(line);line=word
            else:line=(line+' '+word).strip()
        if line:lines.append(line)
    if len(lines)*(size+5)>(190 if cinema else 110):raise ValueError('Caption does not fit the portrait layout')
    return '\n'.join(lines),size


def text_geometry(shot):
    style=shot.get('text_style','gallery')
    if style.startswith('editorial_'):
        return (948,1043,22,'#fff4df' if style=='editorial_light' else '#17242b')
    if style.startswith('cinematic_'):
        return (930,1115,24,'#fff4df' if style=='cinematic_light' else '#17242b')
    return (1090,1210,20,'#19252c')


def text_fades(shot):
    fade_in=shot.get('text_fade_in_s',0);fade_out=shot.get('text_fade_out_s',0)
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in (fade_in,fade_out)):
        raise ValueError('Text fades must be finite nonnegative seconds')
    if fade_in+fade_out>shot['frames']/FPS:
        raise ValueError('Text fades exceed the shot duration')
    return fade_in,fade_out


def render(plan,assets_dir,out):
    assets,music,count=validate(plan,assets_dir)
    font=font_file(plan,assets_dir);font_sha=filehash(font)
    out=Path(out)
    if out.exists() and any(out.iterdir()):raise ValueError('Never overwrite an existing production')
    out.mkdir(parents=True,exist_ok=True)
    before={key:filehash(p) for key,p in assets.items()}
    audio_sha=filehash(music)
    timeline=[];cursor=0
    with tempfile.TemporaryDirectory(prefix='artist-portrait-') as tmp:
        tmp=Path(tmp);clips=[]
        for i,shot in enumerate(plan['shots']):
            image=tmp/f'plate{i}.png';plate(assets[shot['asset_id']],shot).save(image)
            title,size=labels(shot,font)
            title_file=tmp/f'title{i}.txt';title_file.write_text(title,encoding='utf-8')
            sub_file=tmp/f'sub{i}.txt';sub_file.write_text(str(shot.get('subtitle','')),encoding='utf-8')
            frames=shot['frames'];z0=shot.get('zoom_start',1);dz=shot.get('zoom_end',1)-z0
            p=f'(on/{frames-1})';ease=f'({p}*{p}*(3-2*{p}))'
            title_y,sub_y,sub_size,color=text_geometry(shot);ffcolor='0x'+color[1:]
            vf=f"zoompan=z='{z0}+({dz})*{ease}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={frames}:s={W}x{H}:fps={FPS}"
            pan=pan_settings(shot)
            if shot.get('layout')=='reveal_full':
                rz,rx,ry=reveal_geometry(assets[shot['asset_id']],shot)
                rp=f'min(on/{shot["reveal_frames"]-1},1)';re=f'({rp}*{rp}*(3-2*{rp}))'
                vf=(f"zoompan=z='{rz}+(1-{rz})*{re}':x='iw*({rx}+(0.5-{rx})*{re})-iw/zoom/2':"
                    f"y='ih*({ry}+(0.5-{ry})*{re})-ih/zoom/2':d={frames}:s={W}x{H}:fps={FPS}")
            if pan is not None:
                progress=f'(n/{frames-1})';smooth=f'({progress}*{progress}*(3-2*{progress}))'
                vf=(f"crop={W*2}:{H*2}:x='(in_w-out_w)*({pan['start']}+({pan['end']-pan['start']})*{smooth})':y=0,"
                    f'scale={W}:{H}:flags=lanczos,setsar=1')
            if shot.get('text_style')!='none':
                shadow=':shadowcolor=black@0.7:shadowx=2:shadowy=2' if shot.get('text_style') in ('cinematic_light','editorial_light') else ''
                x='(w-text_w)/2' if shot.get('text_style','').startswith('editorial_') else '40'
                fade_in,fade_out=text_fades(shot);alpha=[]
                if fade_in:alpha.append(f'min(1,t/{fade_in})')
                if fade_out:alpha.append(f'min(1,({frames/FPS}-t)/{fade_out})')
                opacity=":alpha='"+'*'.join(alpha)+"'" if alpha else ''
                vf+=(f",drawtext=fontfile={font}:textfile={title_file}:expansion=none:fontsize={size}:fontcolor={ffcolor}:x={x}:y={title_y}:line_spacing=5{shadow}{opacity},"
                     f"drawtext=fontfile={SANS}:textfile={sub_file}:expansion=none:fontsize={sub_size}:fontcolor={ffcolor}:x={x}:y={sub_y}:line_spacing=4{shadow}{opacity}")
            vf+=',format=yuv420p'
            clip=tmp/f'clip{i}.mp4'
            input_options=['-loop','1','-framerate',str(FPS)] if pan is not None else []
            title_spec=shot.get('safe_title');extra_inputs=[];filters=['-vf',vf]
            if title_spec:
                import numpy as np
                rgb,alpha=safe_title_layer(W,H,title_spec['title'],title_spec['artist'])
                overlay=Image.fromarray(rgb[:,:,::-1]);overlay.putalpha(Image.fromarray((alpha[:,:,0]*255).astype(np.uint8)))
                overlay_path=tmp/f'safe{i}.png';overlay.save(overlay_path)
                extra_inputs=['-loop','1','-framerate',str(FPS),'-i',str(overlay_path)]
                start=title_spec.get('start_s',0);end=frames/FPS
                filters=['-filter_complex_threads','1','-filter_complex',f"[0:v]{vf}[base];[1:v]format=rgba,fade=t=in:st={start}:d=0.65:alpha=1,fade=t=out:st={end-.65}:d=0.65:alpha=1[title];[base][title]overlay=0:0:shortest=1,format=yuv420p[out]",'-map','[out]']
            run(['ffmpeg','-nostdin','-v','error',*input_options,'-i',str(image),*extra_inputs,*filters,'-frames:v',str(frames),
                 '-an','-c:v','libx264','-preset','medium','-crf','19','-threads','2',str(clip)])
            clips.append(clip)
            timeline.append(dict(asset_id=shot['asset_id'],start_frame=cursor,end_frame_exclusive=cursor+frames,
                                 purpose=shot['purpose'],crop=shot.get('crop',[0,0,1,1]),
                                 layout=shot.get('layout','gallery'),text_style=shot.get('text_style','gallery'),pan=pan))
            cursor+=frames
        listing=tmp/'clips.txt';listing.write_text(''.join("file '"+str(p)+"'\n" for p in clips))
        video=out/(plan['id']+'.mp4');seconds=count/FPS
        start,fade_in,fade_out=music_timing(plan,count,float('inf'))
        audio_filter=f'atrim=start={start}:duration={seconds},asetpts=PTS-STARTPTS,loudnorm=I=-18:TP=-1.8:LRA=9'
        if fade_in:audio_filter+=f',afade=t=in:d={fade_in}'
        if fade_out:audio_filter+=f',afade=t=out:st={seconds-fade_out}:d={fade_out}'
        run(['ffmpeg','-nostdin','-v','error','-f','concat','-safe','0','-i',str(listing),'-i',str(music),
             '-map','0:v:0','-map','1:a:0','-c:v','copy','-t',str(seconds),
             '-af',audio_filter,
             '-c:a','aac','-b:a','160k','-ar','44100','-ac','2','-movflags','+faststart','-map_metadata','-1',str(video)])
    first=cover_shot(plan);cover=plate(assets[first['asset_id']],first)
    cover_pan=pan_settings(first)
    if cover_pan is not None:
        x=round((cover.width-W*2)*cover_pan['start']);cover=cover.crop((x,0,x+W*2,H*2))
    cover=cover.resize((W,H),Image.Resampling.LANCZOS)
    draw=ImageDraw.Draw(cover);title,size=labels(first,font)
    title_y,sub_y,sub_size,color=text_geometry(first)
    if first.get('text_style')!='none':
        title_font=ImageFont.truetype(font,size);sub_font=ImageFont.truetype(SANS,sub_size)
        subtitle=str(first.get('subtitle',''));centered=first.get('text_style','').startswith('editorial_')
        title_x=(W-max([title_font.getlength(line) for line in title.splitlines()] or [0]))/2 if centered else 40
        sub_x=(W-max([sub_font.getlength(line) for line in subtitle.splitlines()] or [0]))/2 if centered else 40
        draw.multiline_text((title_x,title_y),title,font=title_font,fill=color,spacing=5,align='center' if centered else 'left')
        draw.multiline_text((sub_x,sub_y),subtitle,font=sub_font,fill=color,spacing=4,align='center' if centered else 'left')
    cover.save(out/(plan['id']+'_cover.jpg'),quality=94)
    if plan.get('safe_bookend'):
        spec=plan['safe_bookend']
        with Image.open(assets[first['asset_id']]) as original:
            safe_cover(original,W,H,spec['title'],spec['artist'],out/(plan['id']+'_cover.jpg'))
            safe_cover(original,1080,1350,spec['title'],spec['artist'],out/(plan['id']+'_poster_4x5.jpg'))
    unchanged=all(filehash(assets[key])==value for key,value in before.items()) and filehash(music)==audio_sha and filehash(font)==font_sha
    if not unchanged:raise ValueError('Original assets changed')
    record=dict(schema='artist-portrait-render-v1',status='rendered_needs_review',artist=plan['artist'],
                video=video.name,video_sha256=filehash(video),frames=count,planned_duration_s=seconds,
                source_hashes=before,music_sha256=audio_sha,typography_sha256=font_sha,sources_unchanged=unchanged,timeline=timeline,
                music_excerpt_start_s=start,music_excerpt_end_s=start+seconds,
                emotional_intent=plan.get('emotional_arc'),
                movement='2D camera over authentic stills; no animated people or reconstructed historical footage',
                generative_calls=0,published=False,artistic_approval=False,rights_documentation_present=True,
                note='Technical MP4/ZIP checks delegated to existing delivery V55; full viewing/listening still required')
    (out/'render.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    (out/'recipe.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
    return record


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',type=Path,required=True);parser.add_argument('--assets-dir',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    result=render(json.loads(args.plan.read_text()),args.assets_dir,args.out)
    print(json.dumps(result,ensure_ascii=False))

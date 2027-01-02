#!/usr/bin/env python3
"""Prepare private R2 objects offline. Does NOT upload or deploy anything.

Input is the existing export-studio-production-sources.py result. Output is a
new directory with an object manifest; use a dedicated non-public R2 bucket.
"""
import argparse,json,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import artist_portrait_v1 as renderer

def prepare(sources,destination):
    sources=Path(sources);destination=Path(destination)
    if destination.exists():raise ValueError('Use a new output directory')
    prefix=destination/'private-studio'/'v2';prefix.mkdir(parents=True)
    entries=[]
    def save(path,source=None,data=None,kind='application/octet-stream'):
        f=prefix/path;f.parent.mkdir(parents=True,exist_ok=True)
        if not f.exists():
            if source:shutil.copy2(source,f)
            else:f.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
        entries.append({'key':'private-studio/v2/'+path,'file':str(f.relative_to(destination)),'content_type':kind,'sha256':renderer.filehash(f),'bytes':f.stat().st_size})
    catalog={'templates':[]}
    for row in json.loads((sources/'catalog.json').read_text())['templates']:
        folder=sources/row['id'];assets=folder/'assets';plan=json.loads((folder/'recipe.json').read_text());renderer.validate(plan,assets)
        files=[]
        for e in plan['assets']+[plan['music']]+([plan['typography']] if plan.get('typography') else []):
            files.append({'file':e['file'],'sha256':e['sha256']});save('blobs/'+e['sha256']+'.bin',assets/e['file'])
        work=next(a for a in plan['assets'] if a['id']==row['hero_asset']);hero=assets/work['file']
        # Browser-ready hero is smaller; original bytes remain in the hash blobs.
        from PIL import Image
        target=prefix/'templates'/row['id']/'hero.bin';target.parent.mkdir(parents=True,exist_ok=True)
        with Image.open(hero) as im:
            im=im.convert('RGB');im.thumbnail((1600,1600));im.save(target,format='JPEG',quality=88)
        save('templates/'+row['id']+'/hero.bin',kind='image/jpeg')
        for i,shot in enumerate(plan['shots']):
            asset=next(a for a in plan['assets'] if a['id']==shot['asset_id']);image=renderer.plate(assets/asset['file'],shot)
            if shot.get('pan'):
                x=round((image.width-1440)*shot['pan']['start']);image=image.crop((x,0,x+1440,2560))
            image.thumbnail((540,960));image.save(prefix/'templates'/row['id']/('shot_'+str(i)+'.bin'),format='JPEG',quality=85)
            save('templates/'+row['id']+'/shot_'+str(i)+'.bin',kind='image/jpeg')
        for k,kind in [('cover','image/jpeg'),('video','video/mp4'),('kit','application/zip')]:
            source=folder/Path(row[k]).name
            if source.is_file():save('templates/'+row['id']+'/'+k+'.bin',source,kind=kind)
        catalog['templates'].append({'id':row['id'],'name':row['name'],'subtitle':row['subtitle'],'hero_title':work.get('title',''),'hero_date':work.get('date',''),'recipe':plan,'files':files,'archived_video':(folder/Path(row['video']).name).is_file()})
    for name,target,kind in [('production-studio.html','studio.html','text/html; charset=utf-8'),('production-studio.css','studio.css','text/css'),('production-studio.js','studio.js','text/javascript')]:save('ui/'+target+'.bin',ROOT/'site'/name,kind=kind)
    save('catalog.json',data=catalog,kind='application/json')
    # Deliberately do not seed/reset index.json: existing projects/jobs survive.
    unique={e['key']:e for e in entries}
    (destination/'objects.json').write_text(json.dumps({'schema':'studio-r2-seed-v1','private_bucket_required':True,'objects':list(unique.values())},ensure_ascii=False,indent=2)+'\n')
    return {'templates':len(catalog['templates']),'objects':len(unique),'bytes':sum(e['bytes'] for e in unique.values()),'uploaded':False}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--sources',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(prepare(a.sources,a.out)))

#!/usr/bin/env python3
"""Offline export of existing configured recipes and source bytes for deployment.

Run once to an empty destination outside the repository. Does not download,
render, call providers, expose secrets, or publish. Verifies source hashes.
"""
import argparse,json,shutil,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import artist_portrait_v1 as renderer

def export(destination,mount='/sources'):
    destination=Path(destination).resolve()
    if destination.exists():raise ValueError('Scegli una cartella di destinazione nuova')
    if not Path(mount).is_absolute():raise ValueError('Il percorso di montaggio deve essere assoluto')
    catalog=json.loads((ROOT/'config/studio_production_v1.json').read_text())
    # Validate all original source hashes before writing an export.
    plans={}
    for r in catalog['templates']:
        plan=json.loads((ROOT/r['plan']).read_text());assets=(ROOT/r['assets']).resolve()
        renderer.validate(plan,assets);plans[r['id']]=(plan,assets)
    destination.mkdir(parents=True)
    for r in catalog['templates']:
        plan,assets=plans[r['id']];folder=destination/r['id'];folder.mkdir();target=folder/'assets';target.mkdir()
        for e in plan['assets']+[plan['music']]+([plan['typography']] if plan.get('typography') else []):
            dest=target/e['file'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(assets/e['file'],dest)
        (folder/'recipe.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
        r['plan']=str(Path(mount)/r['id']/'recipe.json');r['assets']=str(Path(mount)/r['id']/'assets')
        for kind in ('video','cover','kit'):
            source=(ROOT/r[kind]).resolve()
            if source.is_file():shutil.copy2(source,folder/source.name)
            r[kind]=str(Path(mount)/r['id']/source.name)
        renderer.validate(plan,target)
    (destination/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
    return dict(templates=len(catalog['templates']),files=sum(1 for p in destination.rglob('*') if p.is_file()),source_hash_validation='passed',mount=mount)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);p.add_argument('--mount',default='/sources');a=p.parse_args()
    print(json.dumps(export(a.destination,a.mount),ensure_ascii=False))

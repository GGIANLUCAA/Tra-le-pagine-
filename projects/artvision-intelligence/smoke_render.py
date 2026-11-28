"""Synthetic isolated technical render only: never a production or a rights clearance."""
import json, tempfile, subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import engine as e
def main():
    with tempfile.TemporaryDirectory() as td:
        b=Path(td); root=b/'isolated'/'projects'/'intelligence';root.mkdir(parents=True)
        e.ROOT=root
        e.save(root/'policy.json',e.P)
        reg=root.parent.parent/'data/archivio-generale/opere.json';reg.parent.mkdir(parents=True);e.save(reg,{'works':[]})
        evidence=b/'fixture.txt';evidence.write_text('SYNTHETIC TEST ONLY: not a real source, license or metric')
        def ref(p):return {'file':str(p),'sha256':e.sha(p)}
        def asset(p,**extra):return {**ref(p),'evidence':ref(evidence),'source':'https://example.invalid/fixture','license_url':'https://example.invalid/test','credits':'Synthetic test only','rights_reviewed':True,'worldwide':True,'commercial':True,'platforms':['facebook'],**extra}
        art=b/'synthetic.png';im=Image.new('RGB',(2400,2400),(38,62,81));d=ImageDraw.Draw(im);d.ellipse((250,400,1700,1800),fill=(191,148,69));d.rectangle((900,100,2100,450),fill=(114,157,153));im.save(art)
        music=b/'tone.wav';subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=220:duration=11','-y',str(music)],check=True)
        font=Path('/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf')
        assert font.is_file()
        score={g:{k:{'points':m,'reason':'synthetic fixture only'} for k,m in lim.items()} for g,lim in e.P['scores'].items()}
        job={'policy_version':e.P['version'],'format':'cinema_standard','purpose':'new_work','publish':False,'paid_calls':False,'work_id':'synthetic_fixture','title':'Synthetic Test','artist':'Fixture','emotion':'fixture only','opening':'fixture only','finale':'fixture only','thesis':'fixture only','social_text':'NOT FOR PUBLICATION','duplicate_check':{'evidence':ref(evidence),'registry_sha256':e.sha(reg),**{k:True for k in ('library_checked','queues_checked','aliases_checked','no_match')}},'benchmarks':[{'url':'https://example.invalid/'+str(i),'observed_at':'fixture','metric':'fixture','format':'fixture','lesson':'fixture','value':1,'page_baseline':1,'duration_seconds':10} for i in range(3)],'estimated_scores':score,'assets':{'art':asset(art,original_and_reproduction=True),'music':asset(music,composition_and_recording=True,sync=True,platform_preflight='PASS')},'font':{**ref(font),'approved_preset':'Critico V2 / ArtVision V6'},'camera':[{'t':0,'x':.5,'y':.5,'zoom':1,'reason':'fixture opening'},{'t':5,'x':.4,'y':.5,'zoom':1.4,'reason':'fixture movement'},{'t':10,'x':.5,'y':.5,'zoom':1,'reason':'fixture closing'}]}
        jf=b/'job.json';e.save(jf,job)
        report=e.render(jf,b/'output')
        assert report['full_decode'] and report['publish'] is False
        assert report['status']=='TECHNICAL_PASS_EDITORIAL_REVIEW_REQUIRED'
        # No successful editorial review is fabricated.
        try:e.review(b/'output',jf)
        except (ValueError,KeyError):pass
        else:raise AssertionError('unreviewed fixture accepted')
        # Verify quarantine and duplicate fail closed.
        job['assets']['music']['credits']='Kevin MacLeod';e.save(jf,job)
        try:e.preflight(jf)
        except ValueError as ex:assert 'quarantine' in str(ex)
        else:raise AssertionError('quarantine bypass')
        job['assets']['music']['credits']='Synthetic test only';e.save(reg,{'works':[{'id':'synthetic_fixture','title':'Synthetic Test','artist':'Fixture'}]});job['duplicate_check']['registry_sha256']=e.sha(reg);e.save(jf,job)
        try:e.preflight(jf)
        except ValueError as ex:assert 'duplicate work' in str(ex)
        else:raise AssertionError('duplicate bypass')
        print('SYNTHETIC_RENDER_FULL_DECODE_PASS; QUARANTINE_AND_DUPLICATE_BLOCK_PASS; NOT_A_PRODUCTION')
if __name__=='__main__':main()

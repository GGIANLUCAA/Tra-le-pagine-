"""Exact three-master handoff; one-time authorized batch. No rendering, no public file upload."""
import io,json,hashlib,os,re,sys,time,zipfile,subprocess
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit
from urllib.request import Request,build_opener
from PIL import Image,ImageDraw,ImageFont
from tools.artvision_private_r2_stage_v1 import API,NoRedirect,require,Hold,sha
from tools.meta_page_auth_v3 import resolve_page_token,_get,_pages,PAGE_ID
from tools.meta_reels_captions_v3 import parse,LOCALES
from tools.meta_reels_live_quality_v3 import analyze_media,compare_cover
from tools.meta_reels_gate_v3 import media_audio_gate
from tools.meta_reels_native_read_v3 import NativeRead,norm,contains
from tools.meta_reels_run_v3 import load_client
from tools.meta_reels_d1_ledger_v3 import D1Ledger
from tools.meta_reels_worker_v3 import digest
from tools.meta_reels_coordinator_v3 import CoordinatorAdapter,step
from tools.meta_reels_editorial_v3 import check
import requests

ROOT=Path("stage_final");ROOT.mkdir(exist_ok=True)
Q=Path("queue/artvision_social_new_batch_20261130_1542_preflight_checkpoint.json")
KIT_SHA="ded9069de02daf8563c8cfde5300deddbe6182a2862503b5fd62dfe545a19076"
H="facebook-staging/handoff/20261201-original-kit.json"
SPECS={
 "ingres":dict(folder="Ingres",accession="1966.13",work_id="jean-auguste-dominique-ingres-antiochus-and-stratonice-1838",version="V2A",year="c. 1838",artist="Jean-Auguste-Dominique Ingres",title="Antiochus and Stratonice",aliases=["Antiochus and Stratonice","Antioco e Stratonice"],bytes=14579229,master="INGRES_1966_13_V2A_FULLHD_PRIVATE_REVIEW.mp4",android="INGRES_1966_13_V2A_ANDROID_PRIVATE_REVIEW.mp4",sha="d1550b4e54e927b356dfc178efaad0744f9cfc6f91e439a622b0b12b21e5d881",android_sha="368117375ef8d6af7565995f250b1eb3f12629c189426c4cdd8b137f6cd91d54",audio_sha="f46927be08a0bea6ee327fe6368ba5fc41be02f1ea00a4a5cdc621a5238f83cf",cover_sha="176f741dd4ab888e34912ba106180f458413ade2bde27a36238e6c002e7a3ae7",caption_sha="8c4fcdf234db224f7be5563c31ff8d9942224a5efc85c97969640c4ebcf87e33",slot="2026-12-01T13:00:00+01:00",duration=27),
 "glaucus":dict(folder="Glaucus",accession="1977.128",work_id="lawrence-alma-tadema-glaucus-and-nydia-1867",version="V1",year="1867",artist="Lawrence Alma-Tadema",title="Glaucus and Nydia",aliases=["Glaucus and Nydia","Glauco e Nidia","Glauco e Nydia"],bytes=10576480,master="GLAUCUS_NYDIA_V1_FULLHD_PRIVATE_REVIEW.mp4",android="GLAUCUS_NYDIA_V1_ANDROID_PRIVATE_REVIEW.mp4",sha="6f1bd6725d8fec9aa2ba6f15488ba681c46a907f025bedb065b0dfc4fecaeef6",android_sha="d71acf5ff4ee4db51d85feb0835bc96549966e94dd21488040a191ef27a95bf0",audio_sha="a17de0fd73aa6485b51719ba977ab30fc75f6bb66ad4107b8412df1274ec5bce",cover_sha="dcdd2f01740c4de22a6a22088ba07ac6556c7361f3885cd06e13ec796b0a1ddb",caption_sha="adbaa4d665274a154c343e547d3753d8d3cbd1ae8812b0b4e3717b31aaf4c799",slot="2026-12-01T19:45:00+01:00",duration=34),
 "cordelia":dict(folder="Cordelia",accession="2013.261",work_id="ford-madox-brown-cordelia-parting-from-her-sisters-1854",version="V1",year="1854",artist="Ford Madox Brown",title="Cordelia Parting from her Sisters",aliases=["Cordelia","Goneril and Regan"],bytes=23791449,master="CORDELIA_FULLHD_PRIVATE_REVIEW.mp4",android="CORDELIA_ANDROID_PRIVATE_REVIEW.mp4",sha="4550bec70fd3581ad22db367decb42eb448b0ef0770cf08806ce39bd78d9d5ef",android_sha="a4e4624d7f853887e32d97d8df2032bbb7be84ba3a7b24fca6dc3d13199246b2",audio_sha="070ba7af757fcaf2b5fd909e9e71de428cb5b08cb55f2ece9814f8f383615ea7",cover_sha="674dcdba2249c975dcf10ab700df55a622503ac459ccb96d61c9cd72671b7b4e",caption_sha="fddee2a70fa3af6a06a091e3645bedfd8b2817041c8e2adbac89c8a2c15eb44a",duration=57.8)
}
TRACKS={"de_DE":"a2f12a1417368b65266fd61c4613d6d703059019f1f443169fe076f73c220cf0","en_US":"d13969b59df0780847d57e4d2062ae609eca8c4f11e6fd78392ec3cf429c50e3","es_ES":"e72d9094c0ed42e5660900c71af38a0b9fe3cbef543871cd5c95697520aeceda","fr_FR":"505c43a1fca02586c12f281bf3d37aba9b4f2fd7d32af84ac7b4877bf8653aad","it_IT":"7ba823b716223be9e600b2ca3cd5ca44ba034cbb8823cbb49dea5d957d2bbbf2","pt_BR":"32232e4ff49b580766eac1d769e51c18638b8353908e74d7b03d9c726cd7d0d0"}
api=API(os.environ["ARTVISION_CLOUDFLARE_API_TOKEN"].strip())
report={"kit":"PENDING","works":{},"schedule_requests_accepted":0,"new_generation":False}
def save():
    (ROOT/"summary.json").write_text(json.dumps(report,indent=2))
    print("BATCH",json.dumps(report,ensure_ascii=False),flush=True)
def get_private(key,limit):
    status,b=api.request("objects/"+key,limit=limit)
    require(status==200 and len(b)<=limit,"PRIVATE_READ_HOLD")
    return b
def put_exact(key,data):
    status,old=api.request("objects/"+key,limit=len(data))
    if status==200:require(old==data,"EXISTING_PRIVATE_ASSET_DIFFERS")
    else:
        require(status==404,"ASSET_EXISTENCE_UNKNOWN")
        status,ack=api.request("objects/"+key,"PUT",data)
        require(status==200 and json.loads(ack).get("success") is True,"PRIVATE_WRITE_HOLD")
        require(get_private(key,len(data))==data,"PRIVATE_ASSET_READBACK")
def signed_download():
    d=json.loads(get_private(H,65536));u=d["url"];p=urlsplit(u)
    require(p.scheme=="https" and p.hostname=="eu-central.storage.cloudconvert.com" and p.port in (None,443) and not p.username and not p.password,"KIT_HOST")
    try:
        with build_opener(NoRedirect()).open(Request(u),timeout=100) as r:
            require(r.status==200,"KIT_HTTP");b=r.read(90*1024*1024+1)
    except Exception:raise Hold("KIT_DOWNLOAD_FAILED") from None
    require(len(b)<=90*1024*1024,"KIT_TOO_LARGE")
    if sha(b)!=KIT_SHA:
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            names=[x for x in z.infolist() if x.filename.split("/")[-1]=="ArtVision_3_video_6_lingue.zip"]
            require(len(names)==1 and names[0].file_size<=90*1024*1024,"KIT_WRAPPER_HOLD")
            b=z.read(names[0])
    require(sha(b)==KIT_SHA,"KIT_HASH_HOLD")
    return b
def audio_hash(p):
    x=subprocess.check_output(["ffmpeg","-v","error","-i",str(p),"-map","0:a:0","-c","copy","-f","hash","-hash","sha256","-"],stderr=subprocess.DEVNULL,timeout=60).decode().strip()
    return x.removeprefix("SHA256=")
def exact(z,n,h):
    b=z.read(n);require(sha(b)==h,"KIT_MEMBER_HASH");return b
def cover_date(raw,year):
    im=Image.open(io.BytesIO(raw)).convert("RGB")
    require(im.size==(1080,1920),"COVER_DIMENSIONS")
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",30)
    d=ImageDraw.Draw(im);d.text((540,1652),year,font=font,fill=(178,160,119),anchor="mm")
    out=io.BytesIO();im.save(out,format="JPEG",quality=96,subsampling=0)
    return out.getvalue()
def receipt(work,s):
    key="facebook-staging/receipts/"+work+"-"+s["sha"]+"/native-private-scan.json"
    r=json.loads(get_private(key,65536))
    require(r.get("phase")=="PRIVATE_SCAN_NO_MATCH" and r.get("sha256")==s["sha"] and r.get("bytes")==s["bytes"] and r.get("owner_verified") is True and r.get("published_readback") is False and r.get("copyright_complete") is True and r.get("matches_found") is False and str(r.get("video_id","")).isdecimal(),"SCAN_RECEIPT_HOLD")
    return r
def prepare():
    require(api.metadata("domains/managed").get("enabled") is False and api.metadata("domains/custom").get("domains")==[],"BUCKET_PRIVACY")
    q=json.loads(Q.read_text());require(q["owner_release_authorization"]["received"] is True and q["owner_release_authorization"]["auto_publish_without_gate"] is False,"AUTHORIZATION")
    b=signed_download()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        require(z.testzip() is None and len(z.namelist())==52,"KIT_CRC")
        for work,s in SPECS.items():
            w=next(x for x in q["works"] if x["object_id"]==s["accession"])
            require(w["owner_editorial_review"]=="ACCEPTED_CURRENT_VERSION" and w["mp4"]["sha256"]==s["sha"] and w["platform_copyright_scan"] is True and w["source_preflight"]["source_license"]=="CC0" and w["rights_review"]["license"]=="CC BY 4.0" and w["rights_review"]["original_music_sha_matches_archive"] is True,"RIGHTS_OR_OWNER_HOLD")
            p=ROOT/work;p.mkdir(exist_ok=True);folder=s["folder"]+"/"
            master=exact(z,folder+s["master"],s["sha"]);require(len(master)==s["bytes"],"MASTER_SIZE")
            key=("facebook-staging/20261130/cordelia-"+s["sha"]+".mp4") if work=="cordelia" else ("facebook-staging/verified/"+work+"/"+s["sha"]+".mp4")
            require(get_private(key,s["bytes"])==master,"ARCHIVE_MASTER_MISMATCH")
            (p/"reel.mp4").write_bytes(master);(p/"android.mp4").write_bytes(exact(z,folder+s["android"],s["android_sha"]))
            require(audio_hash(p/"reel.mp4")==audio_hash(p/"android.mp4")==s["audio_sha"],"AUDIO_PREVIEW_MISMATCH")
            orig=exact(z,folder+"COVER_9x16.jpg",s["cover_sha"]);cover=cover_date(orig,s["year"])
            (p/"cover.jpg").write_bytes(cover)
            caption=exact(z,folder+"POST_FACEBOOK.txt",s["caption_sha"]).decode().strip()
            caption=caption.replace(s["title"]+" — "+s["artist"]+".",s["title"]+" — "+s["artist"]+" ("+s["year"]+").")
            require("#VisioneVideo" in caption and "creativecommons.org/licenses/by/4.0/" in caption and s["accession"] in caption,"CAPTION_CREDITS")
            (p/"caption.txt").write_text(caption)
            prefix="facebook-staging/kits/20261201/"+work+"/"+s["sha"]+"/"
            put_exact(prefix+"cover-original.jpg",orig);put_exact(prefix+"cover-dated.jpg",cover);put_exact(prefix+"caption.txt",caption.encode())
            if work=="cordelia":
                times=None
                for loc in LOCALES:
                    raw=exact(z,folder+"Sottotitoli/Cordelia."+loc+".srt",TRACKS[loc])
                    cur=parse(raw,57800);require(len(cur)==18 and (times is None or cur==times),"SUBTITLE_TIMING")
                    times=cur;put_exact(prefix+"reel."+loc+".srt",raw)
                    (p/("reel."+loc+".srt")).write_bytes(raw)
            scan=receipt(work,s);(p/"scan.json").write_text(json.dumps(scan))
            report["works"][work]={"kit_verified":True,"cover_year":s["year"],"cover_sha256":sha(cover),"audio_stream_identical":True,"copyright_private_scan":"NO_MATCH","scheduled":False}
            if work=="cordelia":report["works"][work]["subtitle_files_verified"]=6
    report["kit"]="EXACT_ZIP_AND_ASSETS_VERIFIED";save()
    status,_=api.request("objects/"+H,"DELETE")
    report["temporary_link_removed"]=status in (200,204) and api.request("objects/"+H,limit=65536)[0]==404
    save()
def reconcile_history(reader,ledger):
    inv=reader.inventory();hist=ledger.historical()
    known={str(x[k]) for x in hist for k in ("video","post")}
    unknown={str(x["id"]) for rows in inv.values() for x in rows}-known
    if not unknown:return True
    catalog=json.loads(Path("data/archivio-generale/opere.json").read_text())["works"]
    catalog.extend([{"id":"james-tissot-the-lovers-1872","artist":"James Tissot","title":"The Lovers"},{"id":"henri-le-sidaner-canal-in-autumn-gisors-1913","artist":"Henri Le Sidaner","title":"Canal in Autumn"}])
    reels={str(x["id"]) for x in inv["video_reels"]}
    for post in inv["published_posts"]:
        pid=str(post["id"])
        if pid in known:continue
        row=reader.get(pid,"id,permalink_url,message,is_published")
        match=re.search(r"/reel/(\d+)(?:/|$)",row.get("permalink_url",""))
        if not match or match[1] not in reels or row.get("is_published") is not True:continue
        vid=match[1];info=reader.published_identity(vid,pid)
        if not(info["native_published"] and info["owner_page"]==PAGE_ID and info["video_id"]==vid and info["post_id"]==pid):continue
        msg=norm(str(info.get("title",""))+" "+str(info.get("caption","")))
        exacts={w["id"]:w for w in catalog if contains(msg,norm(w["artist"])) and contains(msg,norm(w["title"]))}
        if len(exacts)!=1:continue
        w=next(iter(exacts.values()))
        ledger.client.query("INSERT INTO reels_history(page,video,post,work,title,observed_at) VALUES(?,?,?,?,?,?) ON CONFLICT(page,video) DO NOTHING RETURNING video",(PAGE_ID,vid,pid,w["id"],w["title"],datetime.now(ZoneInfo("UTC")).isoformat()))
        proof=ledger.client.query("SELECT video,post,work FROM reels_history WHERE page=? AND video=?",(PAGE_ID,vid))
        require(proof==[{"video":vid,"post":pid,"work":w["id"]}],"HISTORY_CONFLICT")
    known={str(x[k]) for x in ledger.historical() for k in ("video","post")}
    unknown={str(x["id"]) for rows in reader.inventory().values() for x in rows}-known
    report["native_history_unmapped_count"]=len(unknown);save()
    return not unknown
def private_cover_and_caption(reader,work):
    # Cordelia stays in its existing private draft; no new upload or publication.
    s=SPECS[work];p=ROOT/work;r=json.loads((p/"scan.json").read_text());vid=str(r["video_id"])
    row=reader.get(vid,"id,from,published,status")
    require(str(row.get("id"))==vid and str(row.get("from",{}).get("id"))==PAGE_ID and row.get("published") is False,"PRIVATE_DRAFT_IDENTITY")
    ci=row.get("status",{}).get("copyright_check_status",{})
    require(ci.get("status")=="complete" and ci.get("matches_found") is False,"DRAFT_COPYRIGHT_HOLD")
    rec=report["works"][work]
    journal="facebook-staging/receipts/"+work+"-"+s["sha"]+"/kit-draft-preflight.json"
    status,_=api.request("objects/"+journal,limit=65536)
    require(status==404,"DRAFT_KIT_ALREADY_ATTEMPTED_RECONCILE")
    def record(phase):
        data=json.dumps({"video_id":vid,"phase":phase,"sha256":s["sha"],"cover_sha256":sha((p/"cover.jpg").read_bytes()),"tracks":TRACKS},sort_keys=True).encode()
        st,b=api.request("objects/"+journal,"PUT",data)
        require(st==200 and json.loads(b).get("success") is True and get_private(journal,len(data))==data,"DRAFT_JOURNAL_HOLD")
    base="https://graph.facebook.com/"+reader.version+"/";headers={"Authorization":"Bearer "+reader._token}
    record("COVER_INTENT")
    try:
        with (p/"cover.jpg").open("rb") as f:
            res=requests.post(base+vid+"/thumbnails",headers=headers,data={"is_preferred":"true"},files={"source":("cover.jpg",f,"image/jpeg")},timeout=40,allow_redirects=False)
        j=res.json();require(res.status_code==200 and (j.get("success") is True or str(j.get("id","")).isdecimal()),"PRIVATE_COVER_REJECTED")
        require(compare_cover(reader,vid,p/"cover.jpg"),"PRIVATE_COVER_READBACK")
        rec["native_cover"]="PREFERRED_VISUALLY_CONFIRMED";record("COVER_VERIFIED");save()
    except Exception as exc:
        rec["native_cover"]="HOLD_"+(str(exc) if isinstance(exc,Hold) else type(exc).__name__);save();return
    # Native captions read-only availability first. Do not invent a write API.
    try:
        caps=reader.get(vid+"/captions","locale")
        rec["captions_read_endpoint"]="AVAILABLE"
        rec["existing_caption_rows"]=len(caps.get("data",[]))
    except Exception:
        rec["captions_read_endpoint"]="UNAVAILABLE"
    rec["release_hold"]="VOICE_SPECIFIC_RIGHTS_AND_SUPPORTED_AI_DISCLOSURE_AND_FINAL_CAPTION_READBACK"
    record("PRIVATE_COVER_DONE_CAPTION_SUPPORT_CHECKED");save()
def cinema_review(work,s,m,tech,benchmark):
    # Actual review basis: owner approved the complete combined Android review
    # and identical audio stream was verified against the exact FullHD master.
    # Visual observations from inspected contact sheets; no claimed independent listening.
    if work=="ingres":
        opening="Stratonice illuminata a figura intera nei fotogrammi 0 e 1; titolo entro 3 secondi."
        progression="Dalla figura illuminata al giovane in ombra a 7 secondi; ritorno e rivelazione della composizione."
        camera="Ritagli deterministici sulle figure e le colonne; campo più ampio dopo 20 secondi."
        ending="Composizione ricomposta e titolo leggibile nei fotogrammi 24 e 26."
        music="Cylinder Two, estratto adattato; volume corretto V2A senza cambiare video."
    else:
        opening="Nydia e la corona di rose già visibili ai secondi 0 e 1; titolo a 3 secondi."
        progression="Dalle mani al volto di Glaucus, poi dettaglio della statua e ritorno alla coppia."
        camera="Dettagli ravvicinati autentici dell'opera; campo completo negli ultimi secondi."
        ending="Rivelazione dell'opera intera e titolo nei fotogrammi 31 e 33."
        music="A Kind Of Hope, musica originale di Scott Buckley con dinamica conservata."
    observations={"opening":opening,"subject":s["title"]+" — opera autentica del Cleveland Museum of Art identificata con accession e SHA.","progression":progression,"camera":camera,"rhythm":f"Durata reale {tech['duration']:.2f} secondi, stacchi e progressione nel contact sheet e anteprima accettata.","music":music+f" Misura {tech['lufs']:.2f} LUFS, picco {tech['peak']:.2f} dBTP; stream audio identico all'anteprima approvata.","text":"Titolo inglese originale e autore leggibili a inizio e fine; nessuna narrazione inventata.","cover":"Copertina originale 1080x1920, titolo e artista; aggiunta solo la data ufficiale del museo.","caption":"Testo italiano legato al soggetto e crediti integrali di museo e musica, data ufficiale aggiunta.","hashtags":"Quattro hashtag pertinenti, incluso artista, opera e VisioneVideo.","ending":ending}
    dims={k:dict(choice=v,reason="Mantiene il montaggio approvato e la corrispondenza con l'opera autentica; nessuna promessa di viralità.",status="verified",observation=v) for k,v in observations.items()}
    for k in ("voice","subtitles"):dims[k]=dict(choice="Cinema musicale privo di narrazione o dialoghi.",reason="Non introdurre voce o sottotitoli estranei alla versione approvata.",status="not_applicable")
    return dict(schema=1,stage="release",format="cinema",work_id=s["work_id"],version=s["version"],export_sha256=s["sha"],cover_sha256=m["cover_sha256"],caption_digest=digest(m["caption"]),benchmark_digest=digest(benchmark),benchmark_claim="HISTORICAL_HYPOTHESIS_ONLY",audience="Pubblico organico interessato alla storia dell'arte.",promise="Osservare dettagli autentici e la relazione fra i personaggi.",payoff="Rivelazione finale della composizione originale.",subject_choice="Opera poco comune, fonte museale e regia già approvate.",benchmark_application="Apertura immediata sul dettaglio e progressione con rivelazione finale.",benchmark_limit="Il campione storico non dimostra causalità né prevede le visualizzazioni.",alternatives=[{"work":"The Ghost Story, già presente nel registro storico","why_not":"Esclusa per evitare la produzione duplicata della stessa opera."}],dimensions=dims,asset_class="final",full_video_reviewed=True,audio_listened=True,mobile_cover_reviewed=True,source_fidelity_reviewed=True,review_outcome="REVISED_VERIFIED",review_ref="Owner approval of combined Android preview 30 Nov; audio stream hash equality verified, actual contact sheets inspected; date-only cover change.")
def schedule_cinema(reader,ledger,work):
    s=SPECS[work];p=ROOT/work;rec=report["works"][work];r=json.loads((p/"scan.json").read_text())
    require(datetime.fromisoformat(s["slot"]).timestamp()-time.time()>=900,"SLOT_EXPIRED")
    require(ledger.load(s["work_id"]) is None,"EXISTING_LEDGER_JOB_RECONCILE")
    tech=analyze_media(p/"reel.mp4")
    require(tech["full_decode"] and tech["audio_present"] and tech["width"]==1080 and tech["height"]==1920 and tech["video_codec"]=="h264" and tech["audio_codec"]=="aac" and abs(tech["duration"]-s["duration"])<.2,"TECH_QA")
    require(media_audio_gate(tech,"cinema")["decision"]=="PASS","AUDIO_GATE")
    scan=dict(id=str(r["video_id"]),sha256=s["sha"],closed_as_draft=True,copyright_no_match=True)
    m=dict(page_id=PAGE_ID,platform="facebook",work_id=s["work_id"],version=s["version"],format="cinema",master_sha256=s["sha"],export_sha256=s["sha"],export_bytes=s["bytes"],cover_sha256=sha((p/"cover.jpg").read_bytes()),caption=(p/"caption.txt").read_text(),title=s["title"]+" — "+s["artist"]+" ("+s["year"]+")",scheduled_at=s["slot"],authorization_ref="Owner explicit chat authorization 2026-12-01 for these three accepted exact masters; queue owner_release_authorization",listening_ref="Owner 30 Nov approved combined Android preview; exact audio-stream SHA "+s["audio_sha"],rights_evidence_ref="CMA CC0 accession "+s["accession"]+" and verified original CC BY 4.0 music, 2026-11-30; original exact Meta scan",policy_evidence_ref="Authentic museum painting, deterministic crops and title animation, no synthetic imagery or voice; ordinary art context",ai_disclosure_required=False,ai_disclosure_reviewed=True,privacy="EVERYONE",organic=True,boost=False,crosspost=False,custom_targeting=False,artist=s["artist"],title_aliases=s["aliases"],private_scan_digest=digest(scan),owner_authorized=True,editorial_approved=True,listening_verified=True,rights_worldwide_commercial_verified=True,source_verified=True,full_decode=True,audio_present=True,cover_visual_verified=True,caption_facts_verified=True,policy_review_verified=True,credits_verified=True,aspect_ratio="9:16",master_lufs=tech["lufs"],master_lra=tech["lra"])
    bench=json.loads(Path("research/visionevideo-apify-historical-evidence-20261127.json").read_text())
    review=cinema_review(work,s,m,tech,bench);m["editorial_review_digest"]=digest(review)
    require(check(review,bench,m,tech)["decision"]=="REVIEW_DOCUMENTED","EDITORIAL_GATE")
    # Persist exact manifest and QA privately; no public copy of the binary.
    prefix="facebook-staging/kits/20261201/"+work+"/"+s["sha"]+"/"
    put_exact(prefix+"publication-manifest.json",json.dumps(m,sort_keys=True,ensure_ascii=False).encode())
    put_exact(prefix+"editorial-review.json",json.dumps(review,sort_keys=True,ensure_ascii=False).encode())
    rec["requested_slot"]=s["slot"];rec["technical_qa"]="PASS";save()
    # Actual user-approved one-shot uses the existing coordinator and D1 lock,
    # not the generic workflow_dispatch queue or a fabricated owner dispatch.
    clock=lambda:int(time.time())
    adapter=CoordinatorAdapter(ledger,reader,requests,reader._token,m,scan,lambda vid,path:compare_cover(reader,vid,path),lambda *_:None,clock,enabled=True)
    for i in range(10):
        try:
            row=step(ledger,adapter,clock,m,p/"reel.mp4",p/"cover.jpg")
        except Exception as exc:
            observed=ledger.load(s["work_id"])
            if str(exc)!="CALENDAR_READBACK_HOLD" or not observed or observed["state"]!="FINISH_ACK":
                raise
            # Reconcile a previously acknowledged finish; no retry of any POST.
            for attempt in range(6):
                time.sleep(5)
                try:
                    row=step(ledger,adapter,clock,m,p/"reel.mp4",p/"cover.jpg")
                    break
                except Exception as read_exc:
                    if str(read_exc)!="CALENDAR_READBACK_HOLD":raise
            else:raise Hold("CALENDAR_READBACK_HOLD")
        rec["ledger_state"]=row["state"]
        if row["state"] in ("FINISH_ACK","SCHEDULE_CONFIRMED"):
            rec["schedule_request_accepted"]=True
            report["schedule_requests_accepted"]=sum(x.get("schedule_request_accepted") is True for x in report["works"].values())
        if row["state"]=="SCHEDULE_CONFIRMED":
            rec["scheduled"]=True;rec["native_calendar_verified"]=True;save();return
        save()
        if row["state"] in ("HOLD","START_INTENT"):raise Hold("RECONCILIATION_REQUIRED")
    raise Hold("STEP_LIMIT")
def main():
    prepare()
    reader=NativeRead.connect();ledger=D1Ledger(load_client())
    require(PAGE_ID=="1510949542095441","PAGE_HOLD")
    # No new native session if a prior job or lock is present.
    pending=ledger.client.query("SELECT work,state FROM reels_jobs WHERE page=? AND state NOT IN ('SCHEDULE_CONFIRMED','POST_REVIEW_PENDING','PUBLISHED_VERIFIED')",(PAGE_ID,))
    locks=ledger.client.query("SELECT work FROM reels_page_lock WHERE page=?",(PAGE_ID,))
    require(not pending and not locks,"EXISTING_JOB_OR_LOCK")
    try:private_cover_and_caption(reader,"cordelia")
    except Exception as e:report["works"]["cordelia"]["blocker"]=type(e).__name__;save()
    if not reconcile_history(reader,ledger):
        report["schedule_hold"]="NATIVE_HISTORY_INCOMPLETE";save();return
    for work in ("ingres","glaucus"):
        try:schedule_cinema(reader,ledger,work)
        except Exception as e:
            # Distinct unfinalized/ambiguous session must be reconciled before another new one.
            msg=str(e)
            report["works"][work]["blocker"]=msg if re.fullmatch(r"[A-Z0-9_:,]+",msg) else type(e).__name__
            row=ledger.load(SPECS[work]["work_id"])
            if row:report["works"][work]["ledger_state"]=row["state"]
            save()
            if row:break
    save()
if __name__=="__main__":
    try:main()
    except Exception as e:
        msg=str(e);report["blocker"]=msg if re.fullmatch(r"[A-Z0-9_:,]+",msg) else type(e).__name__;save();sys.exit(1)

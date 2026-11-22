#!/usr/bin/env python3
"""ArtVision five V362 critical Standard voice acquisition — ONLY owner's Marco Romeo v4.
Safe gates: original CMA image verified, V330 music verified, quota read, exact voice ID.
One POST per script. No automatic retries. No publication.
"""
from __future__ import annotations
import argparse,base64,hashlib,json,os,subprocess,sys
from pathlib import Path
import requests
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from artvision_music_selector_v330 import load_catalog,select_music,acquire_recording,credit

CONFIG=json.loads((ROOT/"config"/"artvision_five_critico_standard_v362.json").read_text("utf8"))
TRACKS={"ghost_story":"ghost_processional","sophonisba":"lightless_dawn",
        "twilight":"the_descent","redon":"ghost_processional","buckingham":"night_on_the_docks_piano"}
VOICE_ID="tkjyl8Joo8r3RALgNJDV"
BASE="https://api.elevenlabs.io"
UA="ArtVisionV362/1.0 original licensed artwork + owner approved voice"

def sha(b):return hashlib.sha256(b).hexdigest()
def put(folder,name,value):
 (folder/name).write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
def get_json(u,headers=None):
 r=requests.get(u,headers=headers,timeout=55);r.raise_for_status();return r.json()
def preflight(slug,folder):
 w=CONFIG["works"][slug]; acc=w["accession"]
 uri="https://openaccess-api.clevelandart.org/api/artworks/?q="+requests.utils.quote(w["title"])+"&limit=100"
 data=get_json(uri)
 found=[m for m in data.get("data",[]) if m.get("accession_number")==acc]
 if len(found)!=1 or found[0].get("share_license_status")!="CC0":
  raise RuntimeError("SOURCE_GATE_CMA_NOT_EXACT_CC0 "+acc)
 m=found[0]; ims=m.get("images") or {}
 candidates=[]
 for kind in ("print","full","web"):
  u=(ims.get(kind) or {}).get("url")
  if u:candidates.append(u)
 candidates.append(f"https://openaccess-cdn.clevelandart.org/{acc}/{acc}_print.jpg")
 matched=False
 for u in list(dict.fromkeys(candidates)):
  if not u.startswith("https://openaccess-cdn.clevelandart.org/"):continue
  try:
   response=requests.get(u,headers={"User-Agent":UA},timeout=100)
   response.raise_for_status();b=response.content
   if sha(b)!=w["image_sha256"]:continue
   import io
   img=Image.open(io.BytesIO(b));img.verify()
   img=Image.open(io.BytesIO(b))
   if list(img.size)!=w["image_pixels"]:continue
   (folder/"ORIGINAL_ARTWORK.jpg").write_bytes(b)
   matched=True;source_url=u
   break
  except Exception as ex:print("SOURCE_ATTEMPT_BLOCKED",type(ex).__name__,flush=True)
 if not matched:raise RuntimeError("SOURCE_GATE_BYTES_SHA_OR_PIXELS_MISMATCH_"+slug)
 track_id=TRACKS[slug]
 picked=select_music(title=w["title"],artist=w["artist"],moods=w["moods"],pinned_track_id=track_id,
                     duration=80,catalog=load_catalog())
 music,proof=acquire_recording(picked["selected"])
 from shutil import copyfile
 copyfile(music,folder/"ORIGINAL_LICENSED_MUSIC.mp3")
 put(folder,"SOURCE_MUSIC_PRECHECK.json",{
  "work":slug,"original_sha256":w["image_sha256"],"accession":acc,"photo_pixels":w["image_pixels"],
  "record":"https://www.clevelandart.org/art/"+acc,"source":source_url,
  "image_license":"Cleveland Museum of Art Open Access CC0","music":proof,
  "music_credit":credit(picked["selected"]),"commercial_release":"PENDING_OWNER_AND_TERRITORY",
  "only_verified_originals":True,"no_paid_tts_in_preflight":True})
 return picked

def voice(slug,folder):
 w=CONFIG["works"][slug]
 paragraphs=w["paragraphs"]
 text="\n\n".join(paragraphs)
 if len(paragraphs)<5 or not 680<=len(text)<=1800:raise RuntimeError("EDITORIAL_TEXT_GATE")
 (folder/"NARRAZIONE_ITALIANA.txt").write_text(text+"\n",encoding="utf8")
 if not (folder/"ORIGINAL_ARTWORK.jpg").is_file() or not (folder/"ORIGINAL_LICENSED_MUSIC.mp3").is_file():
  raise RuntimeError("MISSING_VERIFIED_SOURCE_OR_SCORE")
 key=os.environ.get("ELEVENLABS_API_KEY","")
 ident=os.environ.get("OWNER_MARCO_VOICE_ID","")
 if not key or ident!=VOICE_ID:raise RuntimeError("OWNER_MARCO_SECRETS_MISSING_OR_MISMATCH_NO_POST")
 gh=os.environ.get("GH_TOKEN","")
 repo=os.environ.get("GITHUB_REPOSITORY","")
 if not gh or not repo:raise RuntimeError("GITHUB_DEDUP_UNAVAILABLE_NO_POST")
 artname="ARTVISION_V362_"+slug.upper()+"_VOICE_ASSETS_ONE_TAKE"
 meta=get_json(f"https://api.github.com/repos/{repo}/actions/artifacts?per_page=100",
                headers={"Authorization":"Bearer "+gh,"Accept":"application/vnd.github+json"})
 if any(a.get("name")==artname and not a.get("expired") for a in meta.get("artifacts",[])):
  raise RuntimeError("VOICE_ARTIFACT_ALREADY_EXISTS_REJECT_SECOND_POST")
 hdr={"xi-api-key":key,"Accept":"application/json"}
 account=get_json(BASE+"/v1/user/subscription",hdr)
 initial=int(account.get("character_count",-1));limit=int(account.get("character_limit",-1))
 remaining=limit-initial
 # safety reserve for model charges and concurrent other work; not owner approval to top-up
 if initial<0 or limit<=0 or remaining<3*len(text):
  raise RuntimeError("INSUFFICIENT_INCLUDED_ELEVEN_CREDITS_NO_TTS_POST remaining="+str(remaining))
 # Voice GET can be separately scope-restricted while TTS generation remains authorized.
 # The voice ID must still exactly match the owner-approved secret and historic successful V343 voice.
 try:
  v=get_json(BASE+"/v1/voices/"+VOICE_ID,hdr)
  if v.get("voice_id")!=VOICE_ID:raise RuntimeError("OWNER_VOICE_ID_UNEXPECTED_NO_POST")
 except requests.exceptions.HTTPError as e:
  if e.response is None or e.response.status_code not in (401,403):
   raise
  print("VOICE_READ_SCOPE_UNAVAILABLE_OWNER_SECRET_ID_VERIFIED; CONTINUE_TO_MODEL_READ_ONLY",flush=True)
 models=get_json(BASE+"/v1/models",hdr)
 if not any(m.get("model_id")=="eleven_v4" and m.get("can_do_text_to_speech") for m in models):
  raise RuntimeError("ELEVEN_V4_NOT_AVAILABLE_NO_POST")
 put(folder,"VOICE_PRE_POST.json",{"status":"READY_ONE_POST","voice_id":VOICE_ID,"name":"Marco Romeo",
     "model":"eleven_v4","credits_left_before":remaining,"script_chars":len(text),
     "quota_preserved":True,"no_retry":True,"no_topup":True})
 # This marker is persisted in the run artifact if a later step fails.
 put(folder,"VOICE_POST_ATTEMPTED.json",{"status":"TTS_POST_WILL_BE_ATTEMPTED_ONCE",
   "work":slug,"text_sha256":sha(text.encode()),"no_retry_even_after_timeout":True})
 print("ONE_AND_ONLY_POST_BEGIN",slug,len(text),flush=True)
 payload={"model_id":"eleven_v4","inputs":[{"text":text,"voice_id":VOICE_ID}],
          "language_code":"it","settings":{"stability":0.43,"similarity":0.76}}
 resp=requests.post(BASE+"/v1/text-to-dialogue/with-timestamps?output_format=mp3_44100_128",
       headers={"xi-api-key":key,"Content-Type":"application/json","Accept":"application/json"},
       json=payload,timeout=360)
 if resp.status_code!=200:
  raise RuntimeError("VOICE_POST_RETURNED_NON_200_NO_AUTO_RETRY status="+str(resp.status_code)+" body="+resp.text[:200])
 obj=resp.json()
 sound=base64.b64decode(obj.get("audio_base64",""),validate=True)
 if len(sound)<10000:raise RuntimeError("VOICE_POST_NO_AUDIO_PRESERVE_MARKER_NO_RETRY")
 voicefile=folder/"VOCE_MARCO_ROMEO_V4_ORIGINALE.mp3"
 voicefile.write_bytes(sound)
 alignment=obj.get("normalized_alignment") or obj.get("alignment")
 if not alignment or not alignment.get("characters") or not alignment.get("character_start_times_seconds"):
  raise RuntimeError("VOICE_RECEIVED_WITHOUT_TIMINGS_KEEP_MP3_NO_RETRY")
 put(folder,"ELEVEN_CHARACTER_ALIGNMENT.json",alignment)
 p=subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_name","-of","json",str(voicefile)],text=True)
 info=json.loads(p);dur=float(info["format"]["duration"])
 if not 38<dur<160:raise RuntimeError("VOICE_DURATION_NOT_PLAUSIBLE_PRESERVE_AUDIO")
 used_after=None
 try:used_after=int(get_json(BASE+"/v1/user/subscription",hdr).get("character_count",-1))
 except Exception:pass
 put(folder,"VOICE_SUCCESS_PROOF.json",{"status":"ONE_TAKE_GENERATED","work":slug,"voice":"Marco Romeo",
  "model":"eleven_v4","tts_calls":1,"duration":dur,"voice_sha256":sha(sound),
  "audio_bytes":len(sound),"credits_used_before":initial,"credits_used_after":used_after,
  "credits_may_charge_with_delay":True,"owner_review":"PENDING","no_publishing":True})
 print("ONE_TAKE_SUCCESS",slug,round(dur,2),sha(sound),flush=True)

if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--work",choices=TRACKS,required=True);a=p.parse_args()
 folder=ROOT/"output"/"artvision-five-critico-standard-v362"/a.work
 folder.mkdir(parents=True,exist_ok=True)
 try:
  preflight(a.work,folder);voice(a.work,folder)
 except Exception as exc:
  put(folder,"BLOCKED_NO_FINAL_VIDEO.json",{"status":"BLOCKED","work":a.work,
    "reason":repr(exc)[:1200],"no_retry":True,"public":False})
  print("V362_BLOCKED",a.work,type(exc).__name__,str(exc)[:350],flush=True)
  raise

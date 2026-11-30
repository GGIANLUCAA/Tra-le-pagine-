import copy
import unittest
from tools.meta_reels_gate_v3 import manifest_gate,finish_gate,calendar_gate,post_gate,media_audio_gate,PASS,HOLD,PAGE

NOW="2026-11-29T19:00:00+01:00"
WHEN="2026-11-29T19:45:00+01:00"
def fixtures():
    m=dict(page_id=PAGE,platform="facebook",format="cinema",work_id="CMA:2022.140",version="V3",authorization_ref="owner-message",listening_ref="owner-approved",rights_evidence_ref="private-proof",policy_evidence_ref="policy-review",master_sha256="a"*64,export_sha256="a"*64,cover_sha256="b"*64,export_bytes=18686291,ai_disclosure_required=False,privacy="EVERYONE",organic=True,boost=False,crosspost=False,custom_targeting=False,aspect_ratio="9:16",matching_public_or_scheduled_count=0,unreconciled_session_count=0,caption="Opera, fonte, musica e licenza. #Arte #Tissot #VisioneVideo",scheduled_at=WHEN,occupied_slots=[])
    for k in ("owner_authorized","editorial_approved","listening_verified","rights_worldwide_commercial_verified","full_decode","audio_present","source_verified","cover_visual_verified","caption_facts_verified","policy_review_verified","ai_disclosure_reviewed","calendar_complete","ledger_complete","lock_acquired","credits_verified"):m[k]=True
    m["music_tracks"]=[dict(title="Synthetic test track",artist="Test composer",provider="Test provider",license_ref="fixture-license",quarantine_review_ref="fixture-review",recording_identity_ref="fixture-identity",source_sha256="c"*64,stem_sha256="d"*64,composition_verified=True,recording_verified=True,sync_verified=True,commercial_verified=True,monetization_verified=True,worldwide_verified=True,platform="facebook",quarantine_status="CLEAR")]
    scan=dict(id="1455760273355138",closed_as_draft=True,copyright_no_match=True,sha256=m["export_sha256"])
    session=dict(id="2083312795719758",owner_page=PAGE,finish_attempt_count=0,upload_receipt_verified=True,uploaded_sha256=m["export_sha256"],preferred_cover_verified=True,cover_sha256=m["cover_sha256"],published=True,status={"video_status":"upload_complete","uploading_phase":{"status":"complete","bytes_transferred":18686291},"processing_phase":{"status":"not_started"},"publishing_phase":{"status":"not_started"},"copyright_check_status":{"status":"complete","matches_found":False}})
    lists={k:dict(complete=True,matching_ids=[]) for k in ("published_posts","scheduled_posts","video_reels")}
    return m,scan,session,lists

class TestGate(unittest.TestCase):
    def setUp(self):self.m,self.scan,self.s,self.l=fixtures()
    def test_manifest(self):self.assertEqual(manifest_gate(self.m,NOW)["decision"],PASS)
    def test_missing_gate_each(self):
        for k in ("owner_authorized","editorial_approved","listening_verified","rights_worldwide_commercial_verified","full_decode","audio_present","source_verified","cover_visual_verified","caption_facts_verified","policy_review_verified","ai_disclosure_reviewed","calendar_complete","ledger_complete","lock_acquired","credits_verified"):
            with self.subTest(k=k):
                m=copy.deepcopy(self.m);m.pop(k);self.assertEqual(manifest_gate(m,NOW)["decision"],HOLD)
    def test_ai_flag(self):
        self.m["ai_disclosure_required"]=True
        self.assertEqual(manifest_gate(self.m,NOW)["decision"],HOLD)
        self.m["ai_disclosure_supported_and_set"]=True
        self.assertEqual(manifest_gate(self.m,NOW)["decision"],PASS)
    def test_narration_voice(self):
        self.m["format"]="critico"
        self.assertIn("VOICE_HOLD",manifest_gate(self.m,NOW)["errors"])
    def test_audience_and_cost(self):
        for k,val in (("privacy","SELF"),("organic",False),("boost",True),("crosspost",True),("custom_targeting",True),("page_id","123")):
            with self.subTest(k=k):
                m=dict(self.m,**{k:val});self.assertEqual(manifest_gate(m,NOW)["decision"],HOLD)
    def test_time_and_duplicate(self):
        for k,val in (("scheduled_at","2026-11-29T19:05:00+01:00"),("occupied_slots",["2026-11-29T18:50:00Z"]),("matching_public_or_scheduled_count",1),("unreconciled_session_count",1),("scheduled_at","2026-11-29T19:45:00")):
            with self.subTest(k=k,val=val):
                self.assertEqual(manifest_gate(dict(self.m,**{k:val}),NOW)["decision"],HOLD)
    def test_tissot_exact_unfinalized(self):
        self.assertEqual(finish_gate(self.m,self.scan,self.s,self.l)["decision"],PASS)
    def test_no_second_finish(self):
        self.s["finish_attempt_count"]=1
        self.assertEqual(finish_gate(self.m,self.scan,self.s,self.l)["decision"],HOLD)
    def test_draft_reuse(self):
        self.s["id"]=self.scan["id"]
        self.assertEqual(finish_gate(self.m,self.scan,self.s,self.l)["decision"],HOLD)
    def test_lifecycle_not_bypassed(self):
        for phase,value in (("processing_phase","complete"),("publishing_phase","complete"),("uploading_phase","error")):
            with self.subTest(phase=phase):
                s=copy.deepcopy(self.s);s["status"][phase]["status"]=value
                self.assertEqual(finish_gate(self.m,self.scan,s,self.l)["decision"],HOLD)
    def test_mismatch_and_claim(self):
        s=copy.deepcopy(self.s);s["status"]["uploading_phase"]["bytes_transferred"]=1
        self.assertEqual(finish_gate(self.m,self.scan,s,self.l)["decision"],HOLD)
        s=copy.deepcopy(self.s);s["status"]["copyright_check_status"]["matches_found"]=True
        self.assertEqual(finish_gate(self.m,self.scan,s,self.l)["decision"],HOLD)
        for k,val in (("uploaded_sha256","c"*64),("owner_page","123"),("preferred_cover_verified",False),("published",None)):
            self.assertEqual(finish_gate(self.m,self.scan,dict(self.s,**{k:val}),self.l)["decision"],HOLD)
    def test_all_listings_required(self):
        for edge in self.l:
            with self.subTest(edge=edge):
                l=copy.deepcopy(self.l);l[edge]["matching_ids"]=["duplicate"]
                self.assertEqual(finish_gate(self.m,self.scan,self.s,l)["decision"],HOLD)
                l=copy.deepcopy(self.l);l[edge]["complete"]=False
                self.assertEqual(finish_gate(self.m,self.scan,self.s,l)["decision"],HOLD)
    def test_calendar_timezone_and_unique(self):
        expected=dict(work_id=self.m["work_id"],video_id=self.s["id"],scheduled_at=WHEN)
        row=dict(expected,scheduled_at="2026-11-29T18:45:00Z",post_id="post1")
        self.assertEqual(calendar_gate(expected,[row],True)["decision"],PASS)
        for rows,complete in (([row,row],True),([],True),([row],False),([dict(row,scheduled_at="2026-11-29T19:45:00Z")],True)):
            self.assertEqual(calendar_gate(expected,rows,complete)["decision"],HOLD)
    def test_post_tissot_alerts(self):
        expected=dict(post_id="post1",video_id=self.s["id"],caption=self.m["caption"],title="The Lovers",master_lufs=-17,master_lra=8.1)
        observed=dict(expected,privacy="EVERYONE",hidden=False,expired=False,matching_public_posts=1,served_lufs=-14.23,served_true_peak=-1.03,served_lra=16.8)
        for k in ("native_published","processing_complete","publishing_complete","copyright_no_match","cover_visual_match","served_full_decode","served_audio_present"):observed[k]=True
        out=post_gate(expected,observed)
        self.assertEqual(out["decision"],PASS)
        for warning in ("POST_AUDIO_LEVEL_REVIEW","POST_AUDIO_PEAK_REVIEW","POST_AUDIO_DYNAMICS_REVIEW","HUMAN_PLAYBACK_VERIFIED_PENDING","MONETIZATION_VERIFIED_PENDING"):self.assertIn(warning,out["warnings"])
        observed["served_audio_present"]=False
        self.assertEqual(post_gate(expected,observed)["decision"],HOLD)
    def test_active_music_quarantine(self):
        for credit in ("Kevin MacLeod", "Kevin Mac Leod", "incompetech.com", "USUAN1500027", "USUAN1100748", "USUAN1100235", "USUAN1700033", "USUAN1100238", "USUAN1100859"):
            with self.subTest(credit=credit):
                m=dict(self.m,caption=self.m["caption"]+" Musica: "+credit)
                self.assertIn("QUARANTINED_MUSIC_HOLD",manifest_gate(m,NOW)["errors"])
        m=dict(self.m,caption=self.m["caption"]+" Musica: Cylinder Two, Chris Zabriskie.")
        self.assertNotIn("QUARANTINED_MUSIC_HOLD",manifest_gate(m,NOW)["errors"])
    def test_music_missing_or_quarantined_without_caption(self):
        for changes in ({"title":"Calmant"},{"artist":"Kevin MacLeod"},{"provider":"Incompetech"},{"isrc":"USUAN1100859"},{"worldwide_verified":False},{"quarantine_status":"UNKNOWN"},{"source_sha256":None},{"recording_verified":False},{"sync_verified":False},{"monetization_verified":False}):
            with self.subTest(changes=changes):
                m=copy.deepcopy(self.m);m["music_tracks"][0].update(changes)
                self.assertEqual(manifest_gate(m,NOW)["decision"],HOLD)
                self.assertEqual(finish_gate(m,self.scan,self.s,self.l)["decision"],HOLD)
        for tracks in (None,[],[None]):
            m=dict(self.m,music_tracks=tracks)
            self.assertEqual(manifest_gate(m,NOW)["decision"],HOLD)
            self.assertEqual(finish_gate(m,self.scan,self.s,self.l)["decision"],HOLD)
    def test_late_music_warning(self):
        out=post_gate({},{"music_restriction_status":"PARTIAL_MUTE"})
        self.assertIn("POST_MUSIC_RESTRICTION_HOLD",out["errors"])
        self.assertIn("POST_MUSIC_RESTRICTION_UNKNOWN",post_gate({}, {})["warnings"])
    def test_bad_manifest_types(self):
        for k,val in (("matching_public_or_scheduled_count",False),("unreconciled_session_count",False),("export_bytes",0),("export_bytes",True),("credits_verified","yes"),("scheduled_at",float("nan"))):
            with self.subTest(k=k,val=val):
                self.assertEqual(manifest_gate(dict(self.m,**{k:val}),NOW)["decision"],HOLD)
    def test_bad_finish_types(self):
        self.assertEqual(finish_gate(self.m,self.scan,dict(self.s,finish_attempt_count=False),self.l)["decision"],HOLD)
        self.assertEqual(finish_gate(self.m,dict(self.scan,id=None),self.s,self.l)["decision"],HOLD)
class TestMeasuredAudio(unittest.TestCase):
    def tech(self,**changes):
        return dict(dict(lufs=-15.5,peak=-2,opening_quiet_seconds=0,longest_quiet_seconds=0),**changes)
    def test_healthy(self):
        self.assertEqual(media_audio_gate(self.tech(),"cinema"),{"decision":PASS,"errors":[],"warnings":[]})
    def test_peak_and_severe_quiet_hold(self):
        self.assertIn("EXPORT_AUDIO_PEAK_HOLD",media_audio_gate(self.tech(peak=-1.09),"cinema")["errors"])
        self.assertIn("EXPORT_AUDIO_TOO_QUIET_HOLD",media_audio_gate(self.tech(lufs=-23),"critico")["errors"])
    def test_opening_is_review_not_automatic_rejection(self):
        r=media_audio_gate(self.tech(lufs=-16.72,opening_quiet_seconds=1.754,longest_quiet_seconds=1.754),"cinema")
        self.assertEqual(r["decision"],PASS)
        self.assertIn("OPENING_QUIET_REVIEW",r["warnings"])
        self.assertIn("EXPORT_AUDIO_TARGET_REVIEW",r["warnings"])
    def test_missing_and_nonfinite_measurements_hold(self):
        for v in (None,float("nan"),float("inf"),False):
            self.assertEqual(media_audio_gate(self.tech(lufs=v),"cinema")["decision"],HOLD)
    def test_raw_silence_parser(self):
        from tools.meta_reels_live_quality_v3 import silence_report
        log="silence_start: 0\nsilence_end: 1.754167 | silence_duration: 1.754167\nsilence_start: 8"
        s=silence_report(log,12)
        self.assertEqual(s["opening_quiet_seconds"],1.754)
        self.assertEqual(s["longest_quiet_seconds"],4)
        self.assertEqual(s["quiet_intervals"],[[0,1.754],[8,12]])
    def test_no_silence(self):
        from tools.meta_reels_live_quality_v3 import silence_report
        self.assertEqual(silence_report("",44)["longest_quiet_seconds"],0)

if __name__=="__main__":unittest.main()

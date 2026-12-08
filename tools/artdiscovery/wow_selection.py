"""Opt-in WOW screening of actual image pixels. Uncalibrated AI curation, not owner approval."""
import math
from archive_v2 import AestheticVision

WOW_PAIRS = {
    "wow_emotion": ("a painting with deeply moving expressive emotion and a compelling atmosphere", "an emotionally flat painting with little expressive impact"),
    "wow_beauty": ("an exceptionally beautiful painting with harmonious light color and composition", "an aesthetically ordinary painting with weak visual harmony"),
    "wow_wonder": ("an extraordinary striking painting that inspires awe at first glance", "an unremarkable painting with little visual impact"),
    "wow_originality": ("a distinctive inventive painting with a memorable unusual subject or composition", "a generic painting with predictable repetitive motifs"),
    "wow_curiosity": ("an intriguing painting with a captivating visual story or mystery", "a painting with little visual narrative or intrigue"),
}
WEIGHTS = {"wow_emotion":25,"wow_beauty":25,"wow_wonder":20,"wow_originality":15,"wow_curiosity":10}

def evaluate(raw, margins, pixels):
    """Explicit heuristic; no forced quotas, no popularity or measured human scores."""
    if type(raw) not in (int,float) or not math.isfinite(raw):
        return {"decision":"REVIEW_UNSCORED","reason":"missing aesthetic evidence"}
    vals = {k:margins.get(k) for k in WEIGHTS}
    if any(type(v) not in (int,float) or not math.isfinite(v) for v in vals.values()):
        return {"decision":"REVIEW_UNSCORED","reason":"incomplete pixel-derived signals"}
    if len(pixels)!=2 or min(pixels)<1:
        return {"decision":"REVIEW_UNSCORED","reason":"invalid pixel dimensions"}
    # A monotonic bounded transform of raw CLIP contrasts, not a probability.
    dimensions={k:round(50+50*math.tanh(v/4),2) for k,v in vals.items()}
    technical=min(100,100*min(pixels)/800)
    score=round(sum(WEIGHTS[k]*dimensions[k]/100 for k in WEIGHTS)+5*technical/100,2)
    positive=sum(v>0 for v in vals.values())
    if score>=72 and raw>=6.8 and positive>=4 and vals["wow_beauty"]>0 and min(pixels)>=600:
        decision="AI_TOP_CANDIDATE"
    elif score>=60 and raw>=6.0 and positive>=3:
        decision="AI_STRONG_RESERVE"
    elif raw>=7.5 and min(pixels)>=600:
        decision="REVIEW_MODEL_DISAGREEMENT"
    else:
        decision="EXCLUDE_FROM_TOP"
    return {"decision":decision,"wow_score":score,"dimensions":dimensions,
            "positive_axes":positive,"technical_resolution_proxy":round(technical,2),
            "model_status":"UNCALIBRATED_HEURISTIC_V1","owner_approved":False,"publication_authorized":False}

class WowVision(AestheticVision):
    """Reuse the existing CLIP image embedding, adding five independent prompt pairs."""
    def __init__(self):
        super().__init__()
        self.groups["proxies"]={**self.groups["proxies"],**WOW_PAIRS}
        self.pairs=[pair for group in self.groups.values() for pair in group.values()]
        inputs=self.processor(text=[p for pair in self.pairs for p in pair],return_tensors="pt",padding=True)
        with self.torch.no_grad():
            encoded=self.model.text_projection(self.model.text_model(**inputs).pooler_output)
            self.text_vectors=self.torch.nn.functional.normalize(encoded,dim=-1)
    def analyze(self,img):
        result=super().analyze(img)
        result["wow_selection"]=evaluate(result.get("aesthetic_raw"),result.get("visual_proxy_margins",{}),img.size)
        return result

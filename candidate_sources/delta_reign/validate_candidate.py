"""Read-only production; builds only Delta Reign in the disposable CI checkout."""
from pathlib import Path
import hashlib
import json
import pickle
import sys
import numpy as np
import cv2

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/"tools")]
import onboard_set
import schema_v1_library_builder as builder

assert cv2.__version__=="4.8.1",cv2.__version__
assert np.__version__=="1.26.4",np.__version__
source=ROOT/"candidate_sources/delta_reign"
output=ROOT/"audit-output"
output.mkdir(exist_ok=True)
seen={}
original=builder.download_card
def tracked(card):
    image=original(card)
    h,w=image.shape[:2]
    assert h>=180 and w>=120 and 1.15<h/w<1.85,(card.card_id,h,w)
    digest=hashlib.sha256(image.tobytes()).hexdigest()
    assert digest not in {v["decodedSha256"] for v in seen.values()},("duplicate image",card.card_id)
    seen[card.card_id]={"url":card.reference_image,"width":w,"height":h,"decodedSha256":digest}
    return image

builder.download_card=tracked
args=["--definition",str(source/"definition.json"),"--variant-evidence",str(source/"variant_evidence.json"),
      "--frontend-root",str(ROOT/"scanner-candidate"),"--apps-script-root",str(ROOT/"apps-candidate"),"--build-library"]
try:
    result=onboard_set.main(args)
finally:
    (output/"images.json").write_text(json.dumps({"downloadDecodedCount":len(seen),"expected":141,"images":seen},indent=2)+"\n")
assert result==3,("V2 should block only missing live Sheet evidence",result)
assert len(seen)==141
pkg=ROOT/"sets/delta_reign"
with (pkg/"card_library.pkl").open("rb") as fh:
    lib=pickle.load(fh)
assert list(lib["cards"])==list(range(1,142))
assert lib["card_count"]==141
assert lib["set_code"]=="DLR"
d=lib["global_descriptors"]
numbers=lib["global_card_numbers"]
assert d.dtype==np.float32 and d.ndim==2 and d.shape[1]==128
assert numbers.dtype==np.uint16 and len(numbers)==len(d)
assert np.isfinite(d).all()
offset=0
for n,record in lib["cards"].items():
    start,end=record["descriptor_start"],record["descriptor_end"]
    assert start==offset and end>start and end<=len(d)
    assert len(record["keypoints"])==end-start
    assert np.all(numbers[start:end]==n)
    offset=end
assert offset==len(d)
plan=json.loads((pkg/"inventory_sheet_plan.json").read_text())
assert len(plan["rows"])==141
assert sum(len(r["inventoryVariants"]) for r in plan["rows"])==233
assert plan["rows"][0]["canonicalCardId"]=="dlr-001"
assert plan["rows"][-1]["canonicalCardId"]=="dlr-141"
summary={"status":"STAGING_PASS_LIVE_SHEET_GATE_OPEN","images":len(seen),"uniqueImageHashes":len(seen),"cards":141,
         "choices":233,"descriptors":len(d),"serializedBytes":(pkg/"card_library.pkl").stat().st_size,
         "first":plan["rows"][0]["name"],"last":plan["rows"][-1]["name"],"promotionGate":"BLOCKED: actual Sheet read-back not supplied"}
(output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print("DELTA REIGN VALIDATED:",json.dumps(summary))

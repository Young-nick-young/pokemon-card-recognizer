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
# Keep original discovery definition immutable and generate the production-targeted candidate.
definition=json.loads((source/"definition.json").read_text())
production=json.loads((source/"production_readback.json").read_text())
PROD_WORKBOOK="1EsYzX-JqWqzksqaOBrvn6xu6RnIzWhqNJhcW2UQAKsE"
PROD_TAB="ME:6"
PROD_TAB_ID=1879649773
assert definition["spreadsheet_id"]==PROD_WORKBOOK
assert (production["spreadsheetId"],production["sheetName"],production["sheetId"])==(PROD_WORKBOOK,PROD_TAB,PROD_TAB_ID)
definition={**definition,"sheet_name":PROD_TAB}
production_definition=output/"production_definition.json"
production_definition.write_text(json.dumps(definition,indent=2)+"\n")
args=["--definition",str(production_definition),"--variant-evidence",str(source/"variant_evidence.json"),
      "--frontend-root",str(ROOT/"scanner-candidate"),"--apps-script-root",str(ROOT/"apps-candidate"),
      "--build-library","--sheet-snapshot",str(source/"production_readback.json")]
try:
    result=onboard_set.main(args)
finally:
    (output/"images.json").write_text(json.dumps({"downloadDecodedCount":len(seen),"expected":141,"images":seen},indent=2)+"\n")
assert result==0,("V2 must pass complete production read-back",result)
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

# Validate the real isolated workbook without changing the future production plan.
# This is an isolated staging read-back gate, never a production approval.
from copy import deepcopy
from variant_evidence import EvidenceError, validate_snapshot_destination, validate_snapshot_cells
from validate_inventory_sheet_v2 import validate_plan, validate_snapshot

snapshot=json.loads((source/"staging_readback.json").read_text())
STAGING_WORKBOOK="1V4yeSNIEzss20kiLyizr7yGZ8T3N8hKGv6u7RPt3wGU"
STAGING_TAB="ME:6"
STAGING_TAB_ID=1282561740
assert definition["spreadsheet_id"]!=STAGING_WORKBOOK
assert plan["sheetName"]==definition["sheet_name"]
staging_plan=deepcopy(plan)
staging_plan["sheetName"]=STAGING_TAB

def validate_staging_target(actual):
    validate_snapshot_destination(actual,staging_plan,STAGING_WORKBOOK)
    if actual["sheetId"]!=STAGING_TAB_ID:
        raise EvidenceError("Snapshot numeric tab ID mismatch")

validate_staging_target(snapshot)
for changed in (
    {"spreadsheetId":definition["spreadsheet_id"]},
    {"sheetName":"Delta Reign"},
    {"sheetId":STAGING_TAB_ID+1},
):
    bad={**snapshot,**changed}
    try:
        validate_staging_target(bad)
    except EvidenceError:
        pass
    else:
        raise AssertionError(("incorrect staging target accepted",changed))

assert not validate_plan(staging_plan)
validate_snapshot_cells(snapshot,staging_plan)
# Require full native structural evidence; no exceptions or synthetic fields.
layout_errors=validate_snapshot(staging_plan,snapshot)
assert not layout_errors,layout_errors
assert plan["sheetName"]==definition["sheet_name"]
validate_snapshot_destination(production,plan,PROD_WORKBOOK)
assert production["sheetId"]==PROD_TAB_ID
validate_snapshot_cells(production,plan)
assert not validate_snapshot(plan,production)
summary.update({
    "status":"PRODUCTION_TARGET_CANDIDATE_PASS",
    "productionWorkbookId":PROD_WORKBOOK,
    "productionTabName":PROD_TAB,
    "productionTabId":PROD_TAB_ID,
    "stagingWorkbookId":STAGING_WORKBOOK,
    "stagingTabName":STAGING_TAB,
    "stagingTabId":STAGING_TAB_ID,
    "wrongTargetRejectionTests":3,
    "fullLayoutErrors":layout_errors,
    "promotionGate":"Candidate evidence passed; actual deployment and live route tests remain separate",
})
(output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
print("DELTA REIGN VALIDATED:",json.dumps(summary))

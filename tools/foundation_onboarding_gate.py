#!/usr/bin/env python3
"""NSO v3 standard-layout companion gate. No network writes or deployment.

Run only in isolated candidate roots. The existing NSO v2 gate remains
mandatory. This tool verifies the added foundation integration against actual
candidate files and the new-tab readback, then runs the existing validators.
Special layouts and different block architectures require separate review.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def literal_after(source, marker):
    require(source.count(marker) == 1, "Missing or ambiguous foundation source literal")
    return json.JSONDecoder().raw_decode(source.split(marker, 1)[1].lstrip())[0]


def canonical_columns(columns):
    result = {}
    for key, column in columns.items():
        key = "reverse-holo" if key == "reverse" else key
        require(key not in result and type(column) is int, "Ambiguous quantity mapping")
        result[key] = column
    return result


def check_foundation(root, frontend, apps, snapshot, sid):
    entries = read(root / "schema_v1_builds.json")["sets"]
    matches = [e for e in entries if e["setId"] == sid]
    require(len(matches) == 1, "Set must be registered exactly once")
    package = root / matches[0]["package"]
    manifest = read(package / "manifest.json")
    catalogue_path = package / manifest["catalogue"]["path"]
    catalogue = read(catalogue_path)["cards"]
    metadata = read(package / "inventory_metadata.json")
    count = len(catalogue)
    ids = [c["cardId"] for c in catalogue]
    require(sid == manifest["setId"] == metadata["setId"] and count == matches[0]["expectedRecords"] == manifest["catalogue"]["expectedRecords"], "Identity/count disagreement")
    require(count > 0 and len(set(ids)) == count, "Duplicate or empty catalogue")
    prefix = manifest["externalIds"]["displayCode"]
    require(ids == [prefix.lower() + "-" + str(i).zfill(3) for i in range(1, count+1)], "Nonstandard identities require custom review")
    inv = manifest["inventory"]
    cols = canonical_columns(inv["quantityColumns"])
    standard = {"normal":6,"reverse-holo":7,"holo":8,"other":9}
    require(cols == standard and inv["startRow"] == 13 and inv["cardIdColumn"] == 17, "Special layout requires custom review")
    registry = literal_after((apps / "InventoryDestinations.gs").read_text(encoding="utf-8"), "const FOUNDATION_V19_REGISTRY =")
    rows = registry["sets"]
    require(len({r["setId"] for r in rows}) == len(rows) and len({r["gid"] for r in rows}) == len(rows), "Duplicate registry destination")
    d = [r for r in rows if r["setId"] == sid]
    require(len(d) == 1, "Numeric destination missing")
    d = d[0]
    gid = d["gid"]
    require(type(gid) is int and gid >= 0 and registry["workbookId"] == snapshot.get("spreadsheetId") and gid == snapshot.get("sheetId") and type(snapshot.get("sheetId")) is int, "Workbook or numeric gid mismatch")
    require(snapshot.get("source") == "live-readback" and d["title"] == snapshot.get("sheetName") == inv["sheetName"], "New tab readback/title mismatch")
    reserved = {v for r in rows for k,v in r.get("special",{}).items() if k.lower().endswith("gid")}
    require(gid not in reserved, "Inventory destination collides with reserved tab")
    require(d["prefix"] == prefix and d["count"] == count and d["headerRow"] == d["frozenRows"] == snapshot.get("freezeRows") == 12 and d["startRow"] == 13 and d["idColumn"] == 17 and d["headers"] == snapshot.get("headers") and canonical_columns(d["quantityColumns"]) == cols and not d["collectorOverrides"] and d["special"]["readApi"] == "cards", "Registry layout disagreement")
    meta = metadata["cards"]
    require([c["cardId"] for c in meta] == ids, "Printing metadata identity order mismatch")
    masks = []
    for card, m in zip(catalogue, meta):
        variants = m["inventoryVariants"]
        require(len(set(variants)) == len(variants) and set(variants) <= set(cols) and set(card["variants"]) == set(variants), "Printing authority disagreement")
        masks.append(format(sum(1 << (cols[v]-6) for v in variants), "x"))
    source = (apps / "InventoryTransactions.gs").read_text(encoding="utf-8")
    authority = literal_after(source, "const F10_ELIGIBILITY = Object.freeze(Object.fromEntries(Object.entries(")
    a = authority[sid]
    data = catalogue_path.read_bytes()
    blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    require(a["blob"] == blob and a["count"] == count and a["masks"] == "".join(masks) and a["allowed"] == sum(int(m,16).bit_count() for m in masks) and not any(c != "0" for c in a.get("legacyZeroMasks","")), "Pinned write eligibility mismatch")
    ui = (frontend / "js/inventory.js").read_text(encoding="utf-8")
    protocol = re.search(r"function usesF09InventoryProtocol\(setId\)\s*\{\s*return\s*(\[[^\]]*\])\.includes\(setId\)", ui, re.S)
    if protocol is not None:
        require(sid in json.loads(protocol.group(1)), "F09 client registration missing")
    else:
        registration = frontend / "js" / "sets" / (sid + ".js")
        require(registration.is_file(), "F09 client registration missing")
        cfg = registration.read_text(encoding="utf-8")
        require('id: "' + sid + '"' in cfg and re.search(r'\binventoryProtocol\s*:\s*"f09"',cfg) is not None and 'window.SetRegistry.get(setId)?.inventoryProtocol === "f09"' in ui, "F09 client registration missing")
    router = (apps / "ScannerAPI.gs").read_text(encoding="utf-8")
    require(('"' + sid + '"') in router or ('FOUNDATION_V19_REGISTRY.sets.filter(c => c.setId === setId)' in router and 'return () => standardInventoryConfig_(setId)' in router), "Router registration missing")
    # Presence checks are structural only; the actual staged recovery suite
    # must also exercise the new set's configuration before release.
    require('if (api === "transactionStatus") return inventoryTxStatus_(config,params);' in router and
            'function inventoryTxStatus_(config,params)' in source and
            "f09-status-v1" in source, "Read-only transaction status route missing")
    require("function matchesF09Receipt(p,r)" in ui and
            'sendQuantityRequest(p.target,p.delta,p.tx,p.endpoint,"transactionStatus")' in ui and
            'sendQuantityRequest(p.target,p.delta,p.tx,p.endpoint,"changeQuantity")' in ui,
            "General same-ID recovery client missing")
    return count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--set", required=True)
    p.add_argument("--recognizer-root", type=Path, default=Path.cwd())
    p.add_argument("--frontend-root", type=Path, required=True)
    p.add_argument("--apps-script-root", type=Path, required=True)
    p.add_argument("--sheet-snapshot", type=Path, required=True)
    args = p.parse_args()
    root, frontend, apps = (v.resolve() for v in (args.recognizer_root,args.frontend_root,args.apps_script_root))
    try:
        count = check_foundation(root,frontend,apps,read(args.sheet_snapshot),args.set)
        print("Foundation source checks PASS:", args.set, count, flush=True)
        cmd = [sys.executable,str(root/"tools/onboard_set.py"),"--set",args.set,"--recognizer-root",str(root),"--frontend-root",str(frontend),"--apps-script-root",str(apps),"--sheet-snapshot",str(args.sheet_snapshot.resolve()),"--build-library"]
        if subprocess.run(cmd,cwd=root).returncode != 0:
            raise ValueError("Existing NSO v2 promotion gate did not pass")
        if subprocess.run([sys.executable,str(root/"tools/validate_inventory_readonly.py")],cwd=root).returncode != 0:
            raise ValueError("Shared offline catalogue regression failed")
        print("V3 standard candidate structural gates PASS. Manual staged transaction, native, live, rollback and approval gates still required. NOT DEPLOYED.")
        return 0
    except Exception as e:
        print("V3 BLOCK:",type(e).__name__,str(e),file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

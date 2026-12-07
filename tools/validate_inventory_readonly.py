"""F10 read-only set/package/route validator. Default: offline. Never writes inventory."""
import argparse
import json
import os
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECOGNIZER = "https://pokemon-card-recognizer.onrender.com"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def parse_response(raw):
    body = raw.strip().lstrip("\ufeff")
    match = re.fullmatch(r"receiveCards\((.*)\);?", body, flags=re.S)
    if match:
        body = match.group(1)
    if body.lower().startswith(("<!doctype html", "<html")):
        raise ValueError("HTML instead of JSON/JSONP; access or route review required")
    return json.loads(body)

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "ScannerReadOnlyValidation/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        raw = response.read(8_000_001)
    require(len(raw) <= 8_000_000, "Response exceeded validation limit")
    return parse_response(raw.decode("utf-8-sig"))

def local_package(entry):
    directory = ROOT / entry["package"]
    manifest = load(directory / "manifest.json")
    catalogue = load(directory / manifest["catalogue"]["path"])
    cards = catalogue["cards"]
    sid, count = entry["setId"], entry["expectedRecords"]
    require(manifest["setId"] == catalogue["setId"] == sid, "Set identity mismatch")
    require(len(cards) == count == manifest["catalogue"]["expectedRecords"], "Count mismatch")
    ids = [c["cardId"] for c in cards]
    require(len(set(ids)) == count and all(isinstance(i, str) and i for i in ids), "Duplicate or blank card IDs")
    allowed = {v["variantId"] for v in manifest["variants"]}
    require(len(allowed) == len(manifest["variants"]), "Duplicate manifest variants")
    for c in cards:
        require(bool(c["name"].strip()), "Blank name")
        variants = c["variants"]
        require(isinstance(variants, list) and len(variants) == len(set(variants)) and set(variants) <= allowed,
                "Invalid card-specific variant list")
    order = sorted(cards, key=lambda c: (c["number"]["sortKey"], c["cardId"]))
    require([c["cardId"] for c in order] == ids, "Unexpected catalogue order")
    require(all(v["inventoryKey"] in manifest["inventory"]["quantityColumns"] for v in manifest["variants"]),
            "Manifest variant/column mapping incomplete")
    require(len(set(manifest["inventory"]["quantityColumns"].values())) == len(manifest["inventory"]["quantityColumns"]),
            "Overlapping manifest quantity columns")
    return cards

def check_public(entry, local):
    sid = entry["setId"]
    live = get_json(RECOGNIZER + "/api/v1/sets/" + urllib.parse.quote(sid, safe="") + "/package")
    require(live["setId"] == sid, "Public package set identity mismatch")
    projection = [(c["cardId"], c["number"]["display"], c["name"], c["variants"]) for c in local]
    # Two accepted public projections use {display, sortKey}; others use text.
    # Preserve exact display text and verify sortKey when the object is supplied.
    public = []
    for c, ref in zip(live["cards"], local):
        number = c["number"]
        if isinstance(number, dict):
            require(number.get("sortKey") == ref["number"]["sortKey"], "Public collector sort key mismatch")
            number = number.get("display")
        require(isinstance(number, str), "Invalid public collector number")
        public.append((c["cardId"], number, c["name"], c["variants"]))
    require(len(live["cards"]) == len(local), "Public package count mismatch")
    require(public == projection, "Public package differs from local reviewed package")

def check_route(entry, local):
    sid = entry["setId"]
    # DRI is the existing separate deployment. Future separate blocks must
    # register a route policy before this validator can cover them.
    separate = sid == "destined-rivals"
    endpoint = os.environ.get("DRI_SCRIPT" if separate else "SHARED_SCRIPT")
    require(bool(endpoint), "Read-only endpoint not configured")
    require(urllib.parse.urlsplit(endpoint).scheme == "https", "HTTPS endpoint required")
    params = {"api": "mepPreview" if sid == "mega-evolution-promos" else "cards",
              "callback": "receiveCards", "_": str(int(time.time()*1000))}
    if sid not in ("ascended-heroes", "destined-rivals"):
        params["setId"] = sid
    obj = get_json(endpoint + "?" + urllib.parse.urlencode(params))
    cards = obj if isinstance(obj, list) else obj.get("cards") if isinstance(obj, dict) and obj.get("success") is True else None
    require(isinstance(cards, list) and len(cards) == len(local), "Inventory route count mismatch")
    expected = [c["cardId"] for c in local]
    require([str(c.get("cardId", "")).lower() for c in cards] == expected, "Inventory ID order mismatch")
    require(all(c.get("row") == i+13 for i,c in enumerate(cards)), "Inventory row mapping mismatch")
    require(all(c.get("name") == ref["name"] for c,ref in zip(cards,local)), "Inventory name mismatch")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true", help="Read only public package and configured inventory GET routes")
    args = parser.parse_args()
    entries = load(ROOT / "schema_v1_builds.json")["sets"]
    require(len({e["setId"] for e in entries}) == len(entries), "Duplicate set registry")
    failures = 0
    total = 0
    for entry in entries:
        sid = entry["setId"]
        total += entry["expectedRecords"]
        try:
            cards = local_package(entry)
            print(f"PASS | {sid} | local package | {len(cards)} identities", flush=True)
        except Exception as e:
            print(f"OPEN | {sid} | local package | {type(e).__name__}", flush=True)
            failures += 1
            continue
        if args.live:
            for label, fn in (("public projection", check_public), ("inventory read", check_route)):
                try:
                    fn(entry, cards)
                    print(f"PASS | {sid} | {label}", flush=True)
                except Exception as e:
                    # Never log URLs, response bodies, inventory quantities or private data.
                    reason = str(e) if isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError) else type(e).__name__
                    print(f"OPEN | {sid} | {label} | {reason}", flush=True)
                    failures += 1
    print(f"READ_ONLY mode={'live' if args.live else 'offline'} sets={len(entries)} identities={total} open={failures}", flush=True)
    return int(failures > 0)

if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Import user-supplied SixByFive v2 TCGplayer exports for review only.
Preserve product names, IDs and finish labels; no prices, downloads or writes to inventory.
"""
import argparse
import json
import re
from pathlib import Path

FINISH={"Normal":"normal","Holofoil":"holo","Reverse Holofoil":"reverse-holo"}

def parse(payload,group_key,group_id):
    meta=payload["meta"]
    if meta["tool"]!="sbf-tcgplayer-set-exporter" or meta["version"]!="2.0.0" or meta["source"]!="tcgcsv.com (TCGPlayer mirror)":
        raise ValueError("Unexpected exporter or version")
    if meta["groupKey"]!=group_key or meta["groupId"]!=group_id:
        raise ValueError("Wrong set namespace")
    entries=payload["byCardId"]
    if not isinstance(entries,dict) or payload["stats"]["mergedKeys"]!=len(entries):
        raise ValueError("Key count mismatch")
    records=[]; seen=set(); excluded=[]
    for key,row in sorted(entries.items()):
        if row["cardId"]!=key or not re.fullmatch(re.escape(group_key)+r"-[0-9]{3}",key):
            raise ValueError("Wrong or unsupported collector namespace")
        number=int(key.rsplit("-",1)[1])
        if number<1: raise ValueError("Invalid collector number")
        ids=row["ids"]["tcgplayer"]
        products=row["tcgplayerProducts"]
        if len(set(ids))!=len(ids) or set(ids)!={p["productId"] for p in products} or len(products)!=len(ids):
            raise ValueError("Product IDs disagree")
        sources={s["productId"]:s for s in row["sources"]}
        if len(sources)!=len(row["sources"]) or set(sources)!=set(ids):
            raise ValueError("Source IDs disagree")
        for p in products:
            pid=p["productId"]; name=p["name"]
            if type(pid) is not int or pid<1 or pid in seen or sources[pid]["name"]!=name:
                raise ValueError("Duplicate or invalid product identity")
            seen.add(pid)
            if not isinstance(name,str) or not name.strip():
                raise ValueError("Invalid product name")
            finish=p["printings"]
            if not isinstance(finish,list) or not all(isinstance(x,str) for x in finish) or len(set(finish))!=len(finish):
                raise ValueError("Invalid printing labels")
            item={"source_card_id":key,"number":number,"productId":pid,"name":name,"raw_printings":finish,"standard_variant_evidence":sorted({FINISH[f] for f in finish if f in FINISH}),"unmapped_subtypes":[f for f in finish if f not in FINISH]}
            if re.search(r"\b(jumbo|oversized|oversize)\b",name,re.I):
                excluded.append(item)
            else:
                records.append(item)
    return {"status":"REVIEW_REQUIRED","source":"SixByFive TCGplayer export (TCGCSV family)","group_key":group_key,"group_id":group_id,"exported_at":meta["exportedAt"],"records":records,"excluded_jumbo":excluded,"card_count":len({r["source_card_id"] for r in records}),"product_count":len(records),"exclusive_printings_verified":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--group-key",required=True)
    p.add_argument("--group-id",type=int,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    report=parse(json.loads(a.input.read_text(encoding="utf-8")),a.group_key,a.group_id)
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    print(f'{report["card_count"]} numbered cards; {report["product_count"]} products; REVIEW_REQUIRED')
if __name__=="__main__":main()

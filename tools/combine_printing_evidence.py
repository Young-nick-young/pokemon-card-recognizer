#!/usr/bin/env python3
"""Combine discovery and marketplace evidence without approving inventory changes."""
import argparse
import json
from pathlib import Path
from reconcile_catalogues import index

FINISH={"normal","reverse-holo","holo"}
SOURCE_FAMILY={"TCGdex API v2":"tcgdex","user-supplied treatment CSV":"tcgodds","local TCGCSV products/prices export":"tcgplayer","official Cardmarket singles export":"cardmarket"}

def combine(catalogue, discovery, marketplace):
    cards=catalogue["cards"]
    known={c["cardId"]:c for c in cards}
    bynum={c["number"]["sortKey"]:c for c in cards}
    if len(known)!=len(cards) or len(bynum)!=len(cards):
        raise ValueError("Duplicate catalogue identities")
    result={cid:{"cardId":cid,"number":c["number"]["sortKey"],"name":c["name"],"evidence":{},"issues":[]} for cid,c in known.items()}
    families=set()
    for report in discovery:
        source=report["source"]
        family=SOURCE_FAMILY.get(source)
        if family not in ("tcgdex","tcgodds") or family in families:
            raise ValueError("Unrecognized or duplicate discovery source")
        families.add(family)
        if report.get("language","en")!="en":
            raise ValueError("English catalogue only")
        indexed=index(report)
        for n,c in indexed.items():
            if n not in bynum or c["name"].strip().casefold()!=bynum[n]["name"].strip().casefold():
                raise ValueError("Discovery identity mismatch")
        for n,c in bynum.items():
            row=result[c["cardId"]]
            if n in indexed:
                row["evidence"][family]={"variants":sorted(indexed[n]["standard_variants"]),"coverage":"declared_flags"}
            else:
                row["issues"].append(family+":missing_identity")
    pending=[]
    for report in marketplace:
        family=SOURCE_FAMILY.get(report["source"])
        if family not in ("tcgplayer","cardmarket") or family in families or report.get("status")!="REVIEW_REQUIRED":
            raise ValueError("Invalid or duplicate marketplace report")
        families.add(family)
        products=set()
        for m in report["matches"]:
            cid=m["cardId"]; pid=m["productId"]
            if cid not in known or type(pid) is not int or pid<1 or pid in products:
                raise ValueError("Unknown identity or duplicate product")
            products.add(pid)
            variants=m["standard_variant_evidence"]
            if not isinstance(variants,list) or not set(variants)<=FINISH:
                raise ValueError("Unknown standard finish")
            entry=result[cid]["evidence"].setdefault(family,{"variants":[],"products":[],"coverage":"positive_evidence_only"})
            entry["variants"]=sorted(set(entry["variants"])|set(variants))
            entry["products"].append(pid)
            if m.get("unmapped_subtypes"):
                result[cid]["issues"].append(family+":unmapped_subtypes")
        for item in report.get("review",[]):
            pending.append({"family":family,"item":item})
    for row in result.values():
        claims=[set(e["variants"]) for e in row["evidence"].values() if e["coverage"]=="declared_flags"]
        positive=set().union(*(set(e["variants"]) for e in row["evidence"].values()))
        if len(claims)>1 and any(c!=claims[0] for c in claims[1:]):
            row["issues"].append("declared_variant_disagreement")
        if any(positive-c for c in claims):
            row["issues"].append("positive_evidence_outside_declared_flags")
        row["observed_variants"]=sorted(positive)
        row["issues"]=sorted(set(row["issues"]))
        row["status"]="REVIEW_REQUIRED"
    rows=sorted(result.values(),key=lambda c:c["number"])
    return {"status":"REVIEW_REQUIRED","source_families":sorted(families),"source_independence_verified":False,"exclusive_printings_verified":False,"card_count":len(rows),"cards_with_conflicts":sum(bool(r["issues"]) for r in rows),"unresolved_marketplace_products":pending,"cards":rows}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalogue",type=Path,required=True)
    p.add_argument("--discovery",type=Path,required=True)
    p.add_argument("--marketplace",type=Path,action="append",default=[])
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    read=lambda x:json.loads(x.read_text(encoding="utf-8"))
    report=combine(read(a.catalogue),read(a.discovery)["reports"],[read(x) for x in a.marketplace])
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    print(f'{report["card_count"]} cards; {report["cards_with_conflicts"]} conflicts; REVIEW_REQUIRED')
if __name__=="__main__":
    main()

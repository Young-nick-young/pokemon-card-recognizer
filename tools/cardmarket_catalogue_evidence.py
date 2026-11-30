#!/usr/bin/env python3
"""Review official Cardmarket catalogue exports using explicitly reviewed ID links.
Catalogue products are not proof of a specific physical finish. No scraping.
"""
import argparse
import json
import re
from pathlib import Path

def integer(value,label):
    if type(value) is not int or value<1:
        raise ValueError("Invalid "+label)
    return value

def reconcile(products,catalogue,links,expansion_ids):
    if not isinstance(products,dict) or not isinstance(products.get("products"),list):
        raise ValueError("Expected official Cardmarket products envelope")
    if not isinstance(expansion_ids,list) or not expansion_ids:
        raise ValueError("Explicit expansion IDs required")
    expansions={integer(x,"expansion ID") for x in expansion_ids}
    known={c["cardId"]:c for c in catalogue["cards"]}
    if len(known)!=len(catalogue["cards"]):
        raise ValueError("Duplicate catalogue identity")
    scoped={}; seen=set(); excluded=0
    for p in products["products"]:
        if p.get("idExpansion") not in expansions:
            continue
        pid=integer(p["idProduct"],"product ID")
        if pid in seen:
            raise ValueError("Duplicate scoped product ID")
        seen.add(pid)
        name=p["name"]
        if not isinstance(name,str) or not name.strip():
            raise ValueError("Invalid product name")
        if re.search(r"\b(jumbo|oversized|oversize)\b",name,re.I):
            excluded+=1
            continue
        # Official Pokemon singles category; fail closed for other categories.
        if p.get("idCategory")!=51:
            continue
        scoped[pid]=p
    if not scoped:
        raise ValueError("No eligible products for requested expansions")
    mapped=[]; used=set()
    if not isinstance(links,list):
        raise ValueError("Expected reviewed link list")
    for link in links:
        pid=integer(link["productId"],"linked product ID")
        cid=link["cardId"]
        if pid in used or pid not in scoped or cid not in known:
            raise ValueError("Duplicate or out-of-scope link")
        if link.get("reviewed") is not True or not isinstance(link.get("evidence"),str) or not link["evidence"].strip():
            raise ValueError("Explicit link review and evidence required")
        if link.get("productName")!=scoped[pid]["name"]:
            raise ValueError("Product label changed since review")
        used.add(pid)
        mapped.append({"cardId":cid,"productId":pid,"productName":scoped[pid]["name"],"evidence":link["evidence"],"standard_variant_evidence":[]})
    pending=[{"productId":pid,"productName":p["name"],"expansionId":p["idExpansion"]} for pid,p in sorted(scoped.items()) if pid not in used]
    return {"status":"REVIEW_REQUIRED","source":"official Cardmarket singles export","expansion_ids":sorted(expansions),"created_at":products.get("createdAt"),"matches":mapped,"review":pending,"excluded_jumbo":excluded,"exclusive_printings_verified":False,"missing_marketplace_card_ids":sorted(set(known)-{r["cardId"] for r in mapped})}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("products","catalogue","links","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--expansion-id",type=int,action="append",required=True)
    a=p.parse_args()
    read=lambda x:json.loads(x.read_text(encoding="utf-8"))
    report=reconcile(read(a.products),read(a.catalogue),read(a.links),a.expansion_id)
    with a.output.open("x",encoding="utf-8") as f:
        json.dump(report,f,ensure_ascii=False,indent=2)
    print(f'{len(report["matches"])} reviewed links; {len(report["review"])} unlinked products; REVIEW_REQUIRED')

if __name__=="__main__":
    main()

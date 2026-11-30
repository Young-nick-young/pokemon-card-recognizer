#!/usr/bin/env python3
"""Reconcile a user-saved Collectr page and permitted SixByFive export locally.
No network, prices, artwork, inventory writes, or automatic printing approval.
"""
import argparse
import json
import re
from html import unescape
from pathlib import Path
from sixbyfive_tcgplayer_evidence import parse

def extract_saved_page(html):
    # This adapter is deliberately pinned to the observed saved-page layout.
    # Fail closed if layout changes, rather than interpreting unrelated text.
    chunks=re.split(r'class="product-card ',html)[1:]
    if not chunks:
        raise ValueError("No saved Collectr product cards")
    rows=[];seen=set()
    for chunk in chunks:
        head=chunk.split('class="flex flex-row flex-wrap justify-between items-center mt-auto"',1)[0]
        def field(pattern,label,required=True):
            m=re.search(pattern,head)
            if not m:
                if required: raise ValueError("Missing Collectr "+label)
                return None
            return unescape(m[1]).strip()
        name=field(r'line-clamp-2 text-card-foreground">([^<]+)',"name")
        number=field(r'<span class="text-xs">•</span><span>([^<]+)',"number")
        finish=field(r'mt-0\.5 text-xs sm:text-sm text-muted-foreground">([^<]+)',"finish")
        pid=field(r'product_(\d+)\.',"product ID",False)
        pid=int(pid) if pid else None
        if pid is not None:
            if pid in seen: raise ValueError("Duplicate Collectr product ID")
            seen.add(pid)
        rows.append({"productId":pid,"name":name,"number":number,"finish":finish})
    return rows

def reconcile(export,html,group_key="MEP",group_id=24451):
    imported=parse(export,group_key,group_id)
    saved=extract_saved_page(html)
    by_id={r["productId"]:r for r in saved if r["productId"] is not None}
    matches=[];used=set()
    for item in imported["records"]:
        row=by_id.get(item["productId"])
        issues=[]
        if row is None:
            issues.append("missing_collectr_product")
        else:
            used.add(row["productId"])
            if not row["number"].isdigit() or int(row["number"])!=item["number"]:
                issues.append("collector_number_conflict")
            if not item["raw_printings"]:
                issues.append("missing_export_finish")
            elif row["finish"] not in item["raw_printings"]:
                issues.append("finish_conflict")
            if re.search(r"\b(jumbo|oversized|oversize|sealed)\b",row["name"],re.I):
                issues.append("physical_card_eligibility_review")
        if item["unmapped_subtypes"]:issues.append("unmapped_finish")
        matches.append({**item,"collectr":row,"issues":issues,"status":"REVIEW_REQUIRED"})
    extras=[]
    for row in saved:
        if row["productId"] in used:continue
        if re.search(r"\b(jumbo|oversized|oversize)\b",row["name"],re.I):reason="jumbo_excluded"
        elif re.search(r"\bsealed\b",row["name"],re.I):reason="sealed_product_not_new_printing"
        elif not row["number"].isdigit():reason="outside_number_namespace"
        else:reason="unmatched_product_review"
        extras.append({**row,"reason":reason})
    return {"status":"REVIEW_REQUIRED","source_independence_verified":False,"physical_release_verified":False,"exclusive_printings_verified":False,"numbered_card_count":imported["card_count"],"export_product_count":imported["product_count"],"collectr_listing_count":len(saved),"matched_product_count":len(used),"products_with_issues":sum(bool(r["issues"]) for r in matches),"records":matches,"collectr_extras":extras,"excluded_export_jumbo":imported["excluded_jumbo"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("export","collectr","output"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    report=reconcile(json.loads(a.export.read_text(encoding="utf-8")),a.collectr.read_text(encoding="utf-8"))
    with a.output.open("x",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
    print(f'{report["matched_product_count"]} matches; {report["products_with_issues"]} conflicts; REVIEW_REQUIRED')
if __name__=="__main__":main()

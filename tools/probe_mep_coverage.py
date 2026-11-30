#!/usr/bin/env python3
"""Read-only MEP source coverage probe. No product data saved or inventory writes."""
import json
import re
from collections import Counter,defaultdict
from urllib.request import Request,urlopen

def read(url,max_bytes=50_000_000):
    with urlopen(Request(url,headers={"User-Agent":"PokemonInventoryScanner/1.0 (catalogue format verification)"}),timeout=60) as r:
        data=r.read(max_bytes+1)
    if len(data)>max_bytes:raise ValueError("Size limit exceeded")
    return json.loads(data)

def main():
    tcg=read("https://api.tcgdex.net/v2/en/sets",5_000_000)
    matches=[s for s in tcg if "promo" in s["name"].casefold() and ("mega" in s["name"].casefold() or s["id"].casefold()=="mep")]
    print(json.dumps({"tcgdex_candidate_sets":matches},ensure_ascii=False),flush=True)
    detail=read("https://api.tcgdex.net/v2/en/sets/mep",5_000_000)
    numbered=[(int(x["localId"]),x["name"]) for x in detail["cards"] if re.fullmatch(r"[0-9]+",str(x["localId"]))]
    counts=Counter(n for n,_ in numbered)
    print(json.dumps({"tcgdex_total_records":len(detail["cards"]),"tcgdex_numbered":len(counts),"missing_from_001_117":sorted(set(range(1,118))-set(counts)),"outside_snapshot":[{"number":n,"name":name} for n,name in numbered if n>117],"nonnumeric_ids":[x["localId"] for x in detail["cards"] if not re.fullmatch(r"[0-9]+",str(x["localId"]))],"duplicate_numbers":[n for n,v in counts.items() if v>1]},ensure_ascii=False),flush=True)
    data=read("https://downloads.s3.cardmarket.com/productCatalog/productList/products_singles_6.json")
    groups=defaultdict(list)
    for p in data["products"]:
        if p.get("idCategory")!=51:continue
        m=re.search(r"\bMEP\s*[- ]?\s*0*(\d{1,3})\b",p["name"],re.I)
        if m: groups[p["idExpansion"]].append((int(m.group(1)),p))
    summary=[]
    for expansion,rows in sorted(groups.items(),key=lambda item:-len(item[1])):
        numbers={n for n,p in rows if not re.search(r"\b(jumbo|oversized|oversize)\b",p["name"],re.I)}
        summary.append({"expansion_id":expansion,"numbered_products":len(rows),"non_jumbo_number_count":len(numbers),"highest_number":max(numbers,default=0),"gaps":[n for n in range(1,max(numbers,default=0)+1) if n not in numbers],"explicit_jumbo_count":sum(bool(re.search(r"\b(jumbo|oversized|oversize)\b",p["name"],re.I)) for n,p in rows),"repeated_number_count":sum(v>1 for v in Counter(n for n,p in rows).values())})
    print(json.dumps({"cardmarket_numbered_mep_expansions":summary,"identity_authority":False,"printing_authority":False},indent=2))
if __name__=="__main__": main()

#!/usr/bin/env python3
"""One read of Cardmarket's official public Pokemon singles download.
No market values or downloaded products are persisted or printed.
"""
import json
from urllib.request import Request,urlopen
from collections import Counter
from cardmarket_catalogue_evidence import reconcile

URL="https://downloads.s3.cardmarket.com/productCatalog/productList/products_singles_6.json"

def main():
    req=Request(URL,headers={"User-Agent":"PokemonInventoryScanner/1.0 (catalogue format verification)"})
    with urlopen(req,timeout=60) as r:
        raw=r.read(50_000_001)
    if len(raw)>50_000_000:
        raise ValueError("Catalogue exceeds safe validation size")
    data=json.loads(raw)
    products=data["products"]
    pokemon=[x for x in products if x.get("idCategory")==51 and type(x.get("idExpansion")) is int and x["idExpansion"]>0]
    if not pokemon:
        raise ValueError("No Pokemon singles")
    expansions=Counter(x["idExpansion"] for x in pokemon)
    expansion=expansions.most_common(1)[0][0]
    # Empty links intentionally: test parsing and scoping, not identity matching.
    report=reconcile(data,{"cards":[]},[],[expansion])
    print(json.dumps({"official_download_parsed":True,"root_fields":sorted(data),"products":len(products),"pokemon_singles":len(pokemon),"expansion_count":len(expansions),"scoped_expansion":expansion,"unlinked_products":len(report["review"]),"excluded_jumbo":report["excluded_jumbo"],"identity_mapping_verified":False,"printing_authority":False},indent=2))
if __name__=="__main__":
    main()

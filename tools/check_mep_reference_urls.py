"""Check MEP image availability through the already used Scrydex reference provider; no storage."""
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from concurrent.futures import ThreadPoolExecutor
import json

def check(n):
    url=f"https://images.scrydex.com/pokemon/mep-{n}/large"
    try:
        with urlopen(Request(url,method="HEAD",headers={"User-Agent":"PokemonInventoryScanner/1.0"}),timeout=12) as r:
            return [n,r.status,r.headers.get("Content-Type","")]
    except HTTPError as e:return [n,e.code,""]
    except Exception as e:return [n,"error",type(e).__name__]
if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=4) as pool: results=list(pool.map(check,range(1,118)))
    print(json.dumps({"available":[n for n,s,t in results if s==200 and t.startswith("image/")],"unverified":[[n,s,t] for n,s,t in results if not(s==200 and t.startswith("image/"))]}))

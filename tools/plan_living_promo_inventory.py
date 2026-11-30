#!/usr/bin/env python3
"""Append-only MEP inventory plan. Operates on explicit reviewed identities only.
No sheet access, writes or promotion. Physical row positions are not collector numbers.
"""
import argparse
import json
import re
from pathlib import Path

def checked(rows,kind):
    if not isinstance(rows,list): raise ValueError("Expected row list")
    seen=set(); result={}
    for row in rows:
        cid=row["card_id"]
        if not re.fullmatch(r"mep-[0-9]{3}",cid) or cid.endswith("-000"):
            raise ValueError("Invalid MEP identity")
        if not isinstance(row["name"],str) or not row["name"].strip():
            raise ValueError("Missing identity name")
        if re.search(r"\b(jumbo|oversized|oversize)\b",row["name"],re.I):
            raise ValueError("Jumbo card blocked")
        if row.get("reviewed") is not True or row.get("release_status")!="released" or row.get("size")!="standard" or not row.get("evidence"):
            raise ValueError("Only reviewed, released, standard-size cards")
        key=cid
        if kind=="printing":
            slug=row["printing_key"]
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug): raise ValueError("Invalid printing key")
            key=cid+":"+slug
            if not row.get("finish") or row["finish"]=="unknown": raise ValueError("Unverified finish")
        if key in seen: raise ValueError("Duplicate identity")
        seen.add(key);result[key]=row
    return result

def plan(previous,proposed):
    if previous.get("set_id")!="mega-evolution-promos" or proposed.get("set_id")!="mega-evolution-promos":
        raise ValueError("Wrong set")
    if proposed.get("status")!="REVIEWED_INPUT": raise ValueError("Explicit reviewed input required")
    out={"set_id":"mega-evolution-promos","status":"PLAN_ONLY","cards":[],"printings":[],"appended_cards":[],"appended_printings":[]}
    for collection,kind in (("cards","card"),("printings","printing")):
        old=checked(previous[collection],kind);new=checked(proposed[collection],kind)
        if old.keys()-new.keys(): raise ValueError("Removal forbidden")
        occupied=set()
        for key,row in old.items():
            pos=row["row"]
            if type(pos) is not int or pos<13 or pos in occupied:raise ValueError("Invalid or duplicate existing row")
            occupied.add(pos)
            # Preserve the full accepted record, excluding only mutable evidence from comparison.
            immutable={k:v for k,v in row.items() if k not in ("row","evidence")}
            candidate={k:v for k,v in new[key].items() if k not in ("row","evidence")}
            if immutable!=candidate or ("row" in new[key] and new[key]["row"]!=pos):
                raise ValueError("Existing identity changed: "+key)
            out[collection].append(dict(row))
        nextrow=max(occupied,default=12)+1
        for key in sorted(new.keys()-old.keys()):
            row=new[key]
            if "row" in row: raise ValueError("Do not supply row for new identity")
            out[collection].append({**row,"row":nextrow})
            out["appended_"+collection].append(key)
            nextrow+=1
        out[collection].sort(key=lambda x:x["row"])
    cards={c["card_id"]:c for c in out["cards"]}
    for p in out["printings"]:
        if p["card_id"] not in cards or p["name"]!=cards[p["card_id"]]["name"]: raise ValueError("Printing parent mismatch")
    if set(cards)-{p["card_id"] for p in out["printings"]}: raise ValueError("Card lacks reviewed printing")
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("previous","proposed","output"):p.add_argument("--"+arg,type=Path,required=True)
    a=p.parse_args();read=lambda x:json.loads(x.read_text(encoding="utf-8"))
    result=plan(read(a.previous),read(a.proposed))
    with a.output.open("x",encoding="utf-8") as f:json.dump(result,f,indent=2)
    print(f'{len(result["appended_cards"])} new cards; {len(result["appended_printings"])} new printings; PLAN_ONLY')
if __name__=="__main__":main()

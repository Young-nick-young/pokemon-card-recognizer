"""Isolated MEP runtime contract. Not registered with production routes.
Recognition identifies a card, not its physical printing. Inventory lookup
requires explicit printing selection and a verified, immutable row mapping.
"""
from types import SimpleNamespace
import re

SET_ID = "mega-evolution-promos"

def build_runtime(plan):
    if plan.get("set_id") != SET_ID or plan.get("status") != "PLAN_ONLY":
        raise ValueError("Expected reviewed append-only promo plan")
    cards={}; printings={}; card_rows=set(); printing_rows=set()
    for c in plan["cards"]:
        cid=c["card_id"]
        if not re.fullmatch(r"mep-[0-9]{3}",cid):raise ValueError("Invalid identity")
        n=int(cid[-3:])
        row=c["row"]
        if not n or n in cards or type(row) is not int or row<13 or row in card_rows:
            raise ValueError("Invalid or duplicate card mapping")
        if c.get("reviewed") is not True or c.get("release_status")!="released" or c.get("size")!="standard":
            raise ValueError("Unreviewed card")
        image=c.get("reference_image","")
        if not isinstance(image,str) or not image.startswith("https://"):
            raise ValueError("Reviewed HTTPS reference image required")
        card_rows.add(row)
        cards[n]={"cardId":cid,"number":n,"displayNumber":f"MEP {n:03}","name":c["name"],"referenceImage":image,"cardRow":row,"printings":[]}
    for p in plan["printings"]:
        cid=p["card_id"]
        n=int(cid[-3:])
        if n not in cards or cards[n]["cardId"]!=cid or p["name"]!=cards[n]["name"]:
            raise ValueError("Orphan printing")
        slug=p["printing_key"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",slug):
            raise ValueError("Invalid printing key")
        key=cid+":"+slug
        row=p["row"]
        if key in printings or type(row) is not int or row<13 or row in printing_rows:
            raise ValueError("Invalid or duplicate printing mapping")
        if p.get("reviewed") is not True or p.get("release_status")!="released" or p.get("size")!="standard" or not p.get("finish") or p["finish"]=="unknown":
            raise ValueError("Unreviewed printing")
        printing_rows.add(row)
        item={"printingId":key,"cardId":cid,"label":slug,"finish":p["finish"],"inventoryRow":row}
        printings[key]=item; cards[n]["printings"].append(item)
    if any(not c["printings"] for c in cards.values()):
        raise ValueError("Missing printing")
    return cards,printings

def recognition_metadata(cards):
    return {n:SimpleNamespace(number=n,display_number=c["displayNumber"],reference_image=c["referenceImage"]) for n,c in cards.items()}

def resolve_matches(result,cards):
    """Read-only mapping of shared engine output to candidate UI choices."""
    if result.get("set_id") not in (None,SET_ID):
        raise ValueError("Wrong recognition set")
    if result.get("status")!="matched":
        return {"status":result.get("status"),"cards":[],"automaticPrinting":False}
    if result.get("set_id")!=SET_ID:
        raise ValueError("Matched result lacks expected set")
    choices=[]
    for m in result.get("top_matches",[]):
        n=m["number"]
        if n not in cards: raise ValueError("Unknown recognition identity")
        choices.append({"card":cards[n],"score":m["score"]})
    if not choices or result.get("best_match",{}).get("number")!=choices[0]["card"]["number"]:
        raise ValueError("Invalid best match")
    return {"status":"matched","confident":bool(result.get("confident")),"cards":choices,"automaticPrinting":False}

def resolve_inventory_target(cards,printings,card_id,printing_id,observed_sheet_id):
    """Validate the observed row identity before returning a write PLAN.
    The live writer must recheck under its own lock; this is not a write API.
    """
    p=printings.get(printing_id)
    if not p or p["cardId"]!=card_id or observed_sheet_id!=printing_id:
        raise ValueError("Printing or sheet identity mismatch")
    if not any(c["cardId"]==card_id for c in cards.values()):
        raise ValueError("Unknown card")
    return {"setId":SET_ID,"cardId":card_id,"printingId":printing_id,"row":p["inventoryRow"],"status":"PLAN_ONLY"}

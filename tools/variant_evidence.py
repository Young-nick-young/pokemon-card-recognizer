"""Read-only, fail-closed evidence and inventory consistency checks for standard sets.

Source claims are reviewed by a person/agent; this validator checks coverage and
internal consistency, not the truth or accessibility of external web pages.
"""
from __future__ import annotations

from datetime import date, datetime, timezone
from urllib.parse import urlsplit
import re

VARIANTS = ("normal", "reverse-holo", "holo", "other")
QTY = dict(zip(VARIANTS, ("normalQty", "reverseHoloQty", "holoQty", "otherQty")))
COLUMNS = {"normal": 6, "reverse": 7, "holo": 8, "other": 9}
DEFINITIONS = [
    ("normal", "Normal", "normal"),
    ("reverse-holo", "Reverse Holo", "reverse"),
    ("holo", "Holo", "holo"),
    ("other", "Other", "other"),
]


class EvidenceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise EvidenceError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def index(records, label, key="cardId"):
    require(isinstance(records, list) and bool(records), label + ": missing records")
    result = {}
    for record in records:
        require(isinstance(record, dict), label + ": invalid record")
        identity = record.get(key)
        require(nonempty(identity) and identity not in result, label + ": missing/duplicate " + str(identity))
        result[identity] = record
    return result


def source_hosts(sources, context, minimum=1):
    require(isinstance(sources, list) and len(sources) >= minimum, context + ": missing source evidence")
    hosts = set()
    for source in sources:
        require(isinstance(source, dict) and nonempty(source.get("url")) and nonempty(source.get("locator")), context + ": source needs URL and exact card/list locator")
        require(source.get("access") == "public-free", context + ": source not reviewed as public/free")
        url = urlsplit(source["url"])
        require(url.scheme == "https" and url.hostname and not url.username and not url.password, context + ": source must be a public HTTPS reference")
        hosts.add(url.hostname.lower().removeprefix("www."))
    return hosts


def validate_evidence(manifest, catalogue, metadata, evidence):
    """Return counts only after exact per-card coverage and explicit decisions pass."""
    set_id = manifest["setId"]
    require(evidence.get("evidenceVersion") == 1 and evidence.get("setId") == set_id, "Evidence version/set ID mismatch")
    require(nonempty(evidence.get("reviewer")), "Evidence reviewer required")
    try:
        reviewed = date.fromisoformat(evidence["reviewedOn"])
    except (ValueError, KeyError, TypeError) as error:
        raise EvidenceError("Evidence review date must be ISO YYYY-MM-DD") from error
    require(reviewed <= date.today(), "Evidence review date is in the future")
    require(evidence.get("scope") == "english-standard-size", "English standard-size review required; custom sets need a separate design")
    require(len(source_hosts(evidence.get("catalogueSources"), "Catalogue", 2)) >= 2, "Catalogue must be cross-checked against two source hosts")
    require([(v.get("variantId"),v.get("label"),v.get("inventoryKey")) for v in manifest["variants"]] == DEFINITIONS, "Standard four-category ID/label/inventory key mapping required")
    require(manifest["inventory"]["quantityColumns"] == COLUMNS, "Standard F:I inventory mapping required")
    require(manifest["inventory"]["startRow"] == 13 and manifest["inventory"]["cardIdColumn"] == 17, "Standard row 13 / Card ID Q layout required")
    require(catalogue.get("setId") == metadata.get("setId") == set_id, "Catalogue/inventory set mismatch")
    cards = index(catalogue.get("cards"), "Catalogue")
    inventory = index(metadata.get("cards"), "Inventory")
    decisions = index(evidence.get("cards"), "Printing evidence")
    require(cards.keys() == inventory.keys() == decisions.keys(), "Printing evidence must cover every exact card ID once")
    require(len(cards) == manifest["catalogue"]["expectedRecords"], "Catalogue count mismatch")
    enabled, deferred = 0, 0
    for card_id, card in cards.items():
        record = decisions[card_id]
        require(record.get("number") == card["number"]["display"] and record.get("name") == card["name"], card_id + ": evidence identity mismatch")
        require(record.get("language") == "en" and record.get("size") == "standard", card_id + ": language/size not reviewed")
        require(not re.search(r"\b(jumbo|oversized)\b", card["name"], re.I), card_id + ": oversized card excluded")
        choices = record.get("variants")
        require(isinstance(choices, dict) and set(choices) == set(VARIANTS), card_id + ": all four printing categories need explicit decisions")
        approved = []
        for variant in VARIANTS:
            decision = choices[variant]
            require(isinstance(decision, dict), card_id + "/" + variant + ": invalid decision")
            status = decision.get("status")
            require(status in ("confirmed", "not-listed", "deferred"), card_id + "/" + variant + ": unknown decision status")
            require(nonempty(decision.get("note")), card_id + "/" + variant + ": reason required")
            if status in ("confirmed", "not-listed"):
                source_hosts(decision.get("sources"), card_id + "/" + variant)
            elif decision.get("sources"):
                source_hosts(decision["sources"], card_id + "/" + variant)
            if status == "confirmed":
                approved.append(variant)
            elif status == "deferred":
                deferred += 1
        require(bool(approved), card_id + ": no confirmed inventory choice")
        require(inventory[card_id].get("inventoryVariants") == approved, card_id + ": inventory differs from reviewed confirmed variants or order")
        require(card.get("variants") == approved, card_id + ": recognition variant mirror differs from reviewed inventory")
        enabled += len(approved)
    return {"cards": len(cards), "choices": enabled, "deferred": deferred}


def validate_projection(manifest, catalogue, metadata, package, plan):
    """Check real public projection and sheet plan against inventory, never rarity guesses."""
    set_id = manifest["setId"]
    require(package.get("setId") == plan.get("setId") == set_id, "Public package/plan set mismatch")
    require(plan.get("sheetName") == manifest["inventory"]["sheetName"], "Sheet plan destination mismatch")
    require(plan.get("startRow") == 13, "Sheet plan start row mismatch")
    require([(v.get("variantId"), v.get("label"), v.get("inventoryKey")) for v in package["variants"]] == DEFINITIONS, "Public variant definitions/column keys mismatch")
    cards = sorted(catalogue["cards"], key=lambda c: c["number"]["sortKey"])
    inventory = index(metadata["cards"], "Inventory")
    public = index(package["cards"], "Public package")
    rows = index(plan["rows"], "Sheet plan", "canonicalCardId")
    ids = [c["cardId"] for c in cards]
    require(ids == list(public) == list(rows) and set(ids) == set(inventory), "Identity/order drift across catalogue, public package, inventory or sheet plan")
    for offset, card in enumerate(cards, 13):
        cid = card["cardId"]
        expected = inventory[cid]["inventoryVariants"]
        shown, row = public[cid], rows[cid]
        require(card.get("variants") == shown.get("variants") == row.get("inventoryVariants") == expected, cid + ": recognition mirror, displayed variants or sheet availability drift")
        number = shown.get("number")
        display = number.get("display") if isinstance(number, dict) else number
        require(display == card["number"]["display"], cid + ": public collector number mismatch")
        if isinstance(number, dict):
            require(number.get("sortKey") == card["number"]["sortKey"], cid + ": public sort key mismatch")
        require(shown.get("name") == card["name"] and shown.get("referenceImage") == card["referenceImage"], cid + ": public identity/image mismatch")
        require(row.get("row") == offset and row.get("name") == card["name"], cid + ": planned row/name mismatch")
        values = row["values"]
        require(values.get("name") == card["name"] and values.get("collectorNumber") == card["number"]["sortKey"], cid + ": planned identity mismatch")
        legacy = card["externalIds"]["legacyInventoryCardId"]
        require(row.get("compatibilityCardId") == values.get("compatibilityCardId") == legacy, cid + ": legacy card ID drift")
        require(values.get("rarity") == inventory[cid].get("rarity") and values.get("cardType") == inventory[cid].get("cardType"), cid + ": planned rarity/type mismatch")
        for variant, key in QTY.items():
            qty = values.get(key)
            require((type(qty) is int and qty == 0) if variant in expected else qty is None, cid + "/" + variant + ": planned quantity cell mismatch")
    return len(cards)


def validate_snapshot_destination(snapshot, plan, spreadsheet_id):
    """Bind read-back to the exact candidate workbook/tab; no writes."""
    require(snapshot.get("source") == "live-readback", "Snapshot must be an actual live read-back, not a generated plan")
    require(nonempty(spreadsheet_id) and snapshot.get("spreadsheetId") == spreadsheet_id, "Snapshot workbook ID mismatch")
    require(snapshot.get("sheetName") == plan.get("sheetName"), "Snapshot tab name mismatch")
    require(type(snapshot.get("sheetId")) is int and snapshot["sheetId"] >= 0, "Snapshot numeric tab ID required")
    try:
        captured = datetime.fromisoformat(snapshot["capturedAt"].replace("Z","+00:00"))
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise EvidenceError("Snapshot capture timestamp must be ISO datetime with timezone") from error
    require(captured.tzinfo is not None and captured <= datetime.now(timezone.utc), "Snapshot timestamp invalid or in future")


def validate_snapshot_cells(snapshot, plan):
    """Read-back must contain literal quantities and actual formulas, not only labels."""
    actual = snapshot.get("rows")
    require(isinstance(actual,list) and len(actual)==len(plan["rows"]), "Snapshot row count mismatch")
    for got,want in zip(actual,plan["rows"],strict=True):
        require(got.get("row")==want["row"], "Snapshot row coordinate mismatch")
        values = got.get("values") or {}
        for key in ("imageFormula","totalFormula","collectionValueFormula"):
            require(values.get(key)==want["values"][key], "Snapshot row "+str(want["row"])+": "+key+" mismatch")
        for variant,key in QTY.items():
            value = values.get(key)
            require((type(value) is int and value==0) if variant in want["inventoryVariants"] else value is None,
                    "Snapshot row "+str(want["row"])+"/"+variant+": literal quantity mismatch")


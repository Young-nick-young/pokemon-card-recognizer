"""Read-only public projection of the {display_name} Schema v1 package."""

import json
from pathlib import Path

from schema_v1_loader import SchemaV1ValidationError, load_schema_v1_package

PACKAGE_DIRECTORY = Path(__file__).parent
EXPECTED_SET_ID = {set_id_repr}

def build_public_package(package_directory=PACKAGE_DIRECTORY):
    package = load_schema_v1_package(package_directory)
    if package.set_id != EXPECTED_SET_ID:
        raise SchemaV1ValidationError(package_directory, [
            "manifest.setId: expected " + repr(EXPECTED_SET_ID) + ", found " + repr(package.set_id)
        ])
    manifest = package.manifest
    ordered_cards = sorted(package.cards, key=lambda card: (card["number"]["sortKey"], card["cardId"]))
    # Inventory metadata is the display authority, not recognition variants.
    metadata = json.loads((Path(package_directory) / "inventory_metadata.json").read_text(encoding="utf-8"))
    records = metadata["cards"]
    by_id = {{entry["cardId"]: entry["inventoryVariants"] for entry in records}}
    declared = {{v["variantId"] for v in manifest["variants"]}}
    if metadata.get("setId") != EXPECTED_SET_ID or len(by_id) != len(records) or set(by_id) != {{c["cardId"] for c in ordered_cards}}:
        raise SchemaV1ValidationError(package_directory, ["Inventory metadata identity mismatch"])
    if any(not isinstance(v,list) or not v or len(v)!=len(set(v)) or not set(v)<=declared for v in by_id.values()):
        raise SchemaV1ValidationError(package_directory, ["Invalid explicit inventory variants"])
    return {{
        "schemaVersion": manifest["schemaVersion"],
        "setId": manifest["setId"],
        "displayName": manifest["displayName"],
        "language": manifest["language"],
        "variants": [{{"variantId": value["variantId"], "label": value["label"], "inventoryKey": value.get("inventoryKey", value["variantId"])}} for value in manifest["variants"]],
        "cards": [{{
            "cardId": card["cardId"],
            "number": {{"display": card["number"]["display"], "sortKey": card["number"]["sortKey"]}},
            "name": card["name"],
            "referenceImage": card["referenceImage"],
            "variants": list(by_id[card["cardId"]]),
        }} for card in ordered_cards],
    }}

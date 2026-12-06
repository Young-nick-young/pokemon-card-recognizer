"""Read-only public projection of the Mega Evolution Promo Cards Schema v1 package."""

from pathlib import Path
import json
from schema_v1_loader import SchemaV1ValidationError, load_schema_v1_package

PACKAGE_DIRECTORY = Path(__file__).parent
EXPECTED_SET_ID = 'mega-evolution-promos'

def build_public_package(package_directory=PACKAGE_DIRECTORY):
    package = load_schema_v1_package(package_directory)
    if package.set_id != EXPECTED_SET_ID:
        raise SchemaV1ValidationError(package_directory, [
            "manifest.setId: expected " + repr(EXPECTED_SET_ID) + ", found " + repr(package.set_id)
        ])
    manifest = package.manifest
    release = json.loads((PACKAGE_DIRECTORY.parents[1] / 'tools' / 'mep_release_registry_candidate.json').read_text(encoding='utf-8'))
    if release['setId'] != EXPECTED_SET_ID or release['status'] != 'REVIEWED_RELEASE_CANDIDATE':
        raise ValueError('MEP release registry unavailable')
    allowed = {}
    for entry in release['registry']:
        allowed.setdefault(entry['cardId'], []).append(entry['variantId'])
    for card in package.cards:
        if not set(allowed.get(card['cardId'], [])).issubset(card['variants']):
            raise ValueError('MEP variant registry drift')
    ordered_cards = sorted(package.cards, key=lambda card: (card["number"]["sortKey"], card["cardId"]))
    return {
        "schemaVersion": manifest["schemaVersion"],
        "setId": manifest["setId"],
        "displayName": manifest["displayName"],
        "language": manifest["language"],
        "inventoryWritesEnabled": False,  # Apps Script activation is a separate gate.
        "releasePrintingCount": len(release["registry"]),
        "variants": [{"variantId": value["variantId"], "label": value["label"]} for value in manifest["variants"]],
        "cards": [{
            "cardId": card["cardId"],
            "number": card["number"]["display"],
            "name": card["name"],
            "referenceImage": card["referenceImage"],
            "variants": allowed.get(card["cardId"], []),
        } for card in ordered_cards],
    }

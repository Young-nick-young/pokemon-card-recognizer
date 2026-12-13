#!/usr/bin/env python3
"""Orchestrate Pokémon Scanner new-set onboarding without deploying production.

This is the glue layer over the existing scaffold, Schema v1 validator,
recognition-library builder, Inventory Sheet Plan v2 validator, and optional
integration roots. It deliberately stops at the promotion gate.
"""
from __future__ import annotations

import argparse
import json
import importlib.util
import subprocess
import tempfile
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(__file__).resolve().parent


class OnboardingError(RuntimeError):
    pass


def python_name(set_id: str) -> str:
    value = set_id.replace("-", "_").replace(".", "_")
    return ("set_" + value) if value[:1].isdigit() else value


def read_json(path: Path):
    with Path(path).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_manifest(recognizer_root: Path, set_id: str):
    path = recognizer_root / "sets" / python_name(set_id) / "manifest.json"
    if not path.exists():
        raise OnboardingError("Set manifest not found: " + str(path))
    manifest = read_json(path)
    if not isinstance(manifest, dict):
        raise OnboardingError("Set manifest root must be an object: " + str(path))
    actual = manifest.get("setId")
    if actual != set_id:
        raise OnboardingError(
            "Manifest setId mismatch: expected " + repr(set_id) + ", found " + repr(actual)
        )
    return manifest


def set_id_from_definition(definition: Path) -> str:
    data = read_json(definition)
    if not isinstance(data, dict):
        raise OnboardingError("Definition root must be an object.")
    value = data.get("set_id")
    if not isinstance(value, str) or not value.strip():
        raise OnboardingError("Definition set_id is required.")
    return value.strip().lower()


def build_one_library(recognizer_root: Path, set_id: str):
    registry_path = recognizer_root / "schema_v1_builds.json"
    data = read_json(registry_path)
    entries = data.get("sets") if isinstance(data, dict) else None
    if not isinstance(entries, list):
        raise OnboardingError("schema_v1_builds.json must contain a sets array.")

    matches = [entry for entry in entries if isinstance(entry, dict) and entry.get("setId") == set_id]
    if len(matches) != 1:
        raise OnboardingError(
            "Build registry must contain " + repr(set_id) + " exactly once; found " + str(len(matches)) + "."
        )

    entry = matches[0]
    package = entry.get("package")
    output = entry.get("output")
    expected = entry.get("expectedRecords")
    if not isinstance(package, str) or not package.strip():
        raise OnboardingError(set_id + " build entry is missing package.")
    if not isinstance(output, str) or not output.strip():
        raise OnboardingError(set_id + " build entry is missing output.")

    sys.path.insert(0, str(recognizer_root))
    try:
        from schema_v1_library_builder import build_library

        build_library(
            set_id=set_id,
            package_directory=recognizer_root / package,
            expected_records=expected,
            output_path=recognizer_root / output,
        )
    finally:
        if sys.path and sys.path[0] == str(recognizer_root):
            sys.path.pop(0)


def validate_set(
    recognizer_root: Path,
    set_id: str,
    frontend_root: Path | None,
    apps_script_root: Path | None,
    require_library: bool,
):
    sys.path.insert(0, str(TOOLS))
    try:
        from validate_set import validate

        return validate(
            set_id=set_id,
            recognizer_root=recognizer_root,
            frontend_root=frontend_root,
            apps_script_root=apps_script_root,
            require_library=require_library,
            integration=frontend_root is not None or apps_script_root is not None,
        )
    finally:
        if sys.path and sys.path[0] == str(TOOLS):
            sys.path.pop(0)


def validate_printing_gate(recognizer_root: Path, set_id: str, frontend_root: Path | None):
    from variant_evidence import validate_evidence, validate_projection
    package_dir = recognizer_root / "sets" / python_name(set_id)
    evidence_file = package_dir / "variant_evidence.json"
    if not evidence_file.is_file():
        print("Printing evidence: NOT CHECKED / no reviewed per-card evidence; promotion blocked")
        return False, False
    manifest = load_manifest(recognizer_root, set_id)
    catalogue = read_json(package_dir / "cards.json")
    metadata = read_json(package_dir / "inventory_metadata.json")
    plan = read_json(package_dir / "inventory_sheet_plan.json")
    summary = validate_evidence(manifest, catalogue, metadata, read_json(evidence_file))
    sys.path.insert(0, str(recognizer_root))
    try:
        spec = importlib.util.spec_from_file_location("_onboarding_public_package", package_dir / "public_package.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        package = module.build_public_package(package_dir)
    finally:
        sys.path.pop(0)
    validate_projection(manifest, catalogue, metadata, package, plan)
    print("Printing evidence / inventory / public catalogue / Sheet plan: PASS", summary)
    if summary["deferred"]:
        print("REVIEW: deferred printing decisions are excluded from scanner choices:", summary["deferred"])
    if frontend_root is None:
        print("Scanner request tests: NOT CHECKED / frontend candidate absent")
        return True, False
    # Execute the real candidate JS modules against the real Python projection.
    # No HTTP requests or inventory writes are made by the harness.
    with tempfile.TemporaryDirectory(prefix="scanner-variant-validation-") as directory:
        package_path = Path(directory) / "public-package.json"
        package_path.write_text(json.dumps(package), encoding="utf-8")
        subprocess.run(["node", str(TOOLS / "validate_variant_requests.js"),
                        str(frontend_root), str(package_path)], check=True, timeout=120)
    return True, True


def validate_sheet_snapshot(recognizer_root: Path, set_id: str, snapshot: Path, apps_script_root: Path):
    plan_path = recognizer_root / "sets" / python_name(set_id) / "inventory_sheet_plan.json"
    if not plan_path.exists():
        raise OnboardingError("Inventory Sheet Plan v2 not found: " + str(plan_path))
    if not snapshot.exists():
        raise OnboardingError("Google Sheet read-back snapshot not found: " + str(snapshot))

    sys.path.insert(0, str(TOOLS))
    try:
        from validate_inventory_sheet_v2 import validate_plan, validate_snapshot

        plan = read_json(plan_path)
        actual = read_json(snapshot)
        from variant_evidence import validate_snapshot_destination
        config = (apps_script_root / (python_name(set_id) + "_config.gs")).read_text(encoding="utf-8")
        match = re.search(r'spreadsheetId[ \t]*:[ \t]*"([^"]+)"', config)
        validate_snapshot_destination(actual, plan, match.group(1) if match else None)
        errors = validate_plan(plan)
        visual_path=plan_path.with_name("inventory_visual_plan.json")
        visual=read_json(visual_path) if visual_path.exists() else None
        errors.extend(validate_snapshot(plan, actual, visual))
        from variant_evidence import validate_snapshot_cells
        validate_snapshot_cells(actual, plan)
    finally:
        if sys.path and sys.path[0] == str(TOOLS):
            sys.path.pop(0)

    if errors:
        print("Google Sheet read-back: FAIL")
        for error in errors:
            print("FAIL ", error)
        return False
    print("Google Sheet read-back: PASS")
    return True


def scaffold(
    definition: Path,
    recognizer_root: Path,
    frontend_root: Path | None,
    apps_script_root: Path | None,
    candidate_output_root: Path | None,
    variant_evidence_path: Path,
):
    sys.path.insert(0, str(TOOLS))
    try:
        from create_set import generate

        return generate(
            definition_path=definition,
            recognizer_root=recognizer_root,
            frontend_root=frontend_root,
            apps_script_root=apps_script_root,
            candidate_output_root=candidate_output_root,
            variant_evidence_path=variant_evidence_path,
        )
    finally:
        if sys.path and sys.path[0] == str(TOOLS):
            sys.path.pop(0)


def print_gate(set_id: str, manifest: dict, library_required: bool, sheet_checked: bool, integration_checked: bool, printing_checked: bool, requests_checked: bool):
    expected = (manifest.get("catalogue") or {}).get("expectedRecords")
    display = manifest.get("displayName") or set_id
    print()
    print("=" * 64)
    print("POKÉMON SCANNER — NEW SET ONBOARDING v2")
    print("=" * 64)
    print("Set:", display, "[" + set_id + "]")
    print("Cards:", expected)
    print("Schema/package validation: PASS")
    print("Recognition library:", "PASS / required" if library_required else "NOT BUILT / not requested")
    print("Google Sheet read-back:", "PASS" if sheet_checked else "NOT CHECKED / snapshot not supplied")
    print("Printing evidence + public/Sheet agreement:", "PASS" if printing_checked else "NOT CHECKED")
    print("Actual frontend variant + Add/Undo request tests:", "PASS" if requests_checked else "NOT CHECKED")
    missing = []
    if not printing_checked:
        missing.append("reviewed card-specific printing evidence and inventory/public/plan agreement")
    if not requests_checked:
        missing.append("actual frontend variant / Add/Undo request tests")
    if not library_required:
        missing.append("recognition library build/validation")
    if not sheet_checked:
        missing.append("Google Sheet read-back")
    if not integration_checked:
        missing.append("frontend + Apps Script integration validation")

    print()
    if missing:
        print("STAGING STATUS: PASS")
        print("PROMOTION GATE: BLOCKED")
        for item in missing:
            print("BLOCK ", item)
    else:
        print("PROMOTION GATE: PASS")
    print("PRODUCTION STATUS: NOT DEPLOYED")
    print("No Render, Apps Script, production Sheet, or frontend production deployment was performed.")
    return not missing


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Run the Pokémon Scanner new-set onboarding pipeline and stop at the production promotion gate."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--definition", type=Path, help="Normalized JSON definition for a new set candidate.")
    source.add_argument("--set", dest="set_id", help="Existing Schema v1 set ID for regression validation.")
    parser.add_argument("--recognizer-root", type=Path, default=ROOT)
    parser.add_argument("--frontend-root", type=Path)
    parser.add_argument("--apps-script-root", type=Path)
    parser.add_argument("--candidate-output-root", type=Path)
    parser.add_argument("--build-library", action="store_true", help="Build only this set's recognition library before validation.")
    parser.add_argument("--variant-evidence", type=Path, help="Reviewed per-card printing evidence required with --definition; stored with the candidate.")
    parser.add_argument("--sheet-snapshot", type=Path, help="Optional Google Sheet read-back snapshot JSON to compare with Inventory Sheet Plan v2.")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    recognizer_root = args.recognizer_root.resolve()
    frontend_root = args.frontend_root.resolve() if args.frontend_root else None
    apps_script_root = args.apps_script_root.resolve() if args.apps_script_root else None
    candidate_output_root = args.candidate_output_root.resolve() if args.candidate_output_root else None

    if (frontend_root is None) != (apps_script_root is None):
        print("FAIL: --frontend-root and --apps-script-root must be supplied together for integration validation.", file=sys.stderr)
        return 2

    if args.definition and not args.variant_evidence:
        print("BLOCK: --definition requires --variant-evidence. No candidate files were generated.", file=sys.stderr)
        return 3
    if args.variant_evidence and not args.definition:
        print("FAIL: regression uses the candidate's stored variant_evidence.json.", file=sys.stderr)
        return 2
    if args.sheet_snapshot and apps_script_root is None:
        print("FAIL: read-back requires candidate integration roots to verify the workbook destination.", file=sys.stderr)
        return 2

    try:
        if args.definition:
            definition = args.definition.resolve()
            set_id = set_id_from_definition(definition)
            print("Stage 1/5 — Scaffold candidate")
            scaffold(definition, recognizer_root, frontend_root, apps_script_root, candidate_output_root, args.variant_evidence.resolve())
        else:
            set_id = str(args.set_id).strip().lower()
            print("Stage 1/5 — Existing set regression mode (no scaffold changes)")

        manifest = load_manifest(recognizer_root, set_id)

        if args.build_library:
            print("Stage 2/5 — Build recognition library for", set_id)
            build_one_library(recognizer_root, set_id)
        else:
            print("Stage 2/5 — Recognition-library build skipped")

        print("Stage 3/5 — Schema / inventory / integration validation")
        if not validate_set(
            recognizer_root,
            set_id,
            frontend_root,
            apps_script_root,
            require_library=args.build_library,
        ):
            print("\nPROMOTION GATE: FAIL")
            print("PRODUCTION STATUS: NOT DEPLOYED")
            return 1

        print("Stage 4/5 — Printing evidence, public/Sheet agreement and actual scanner request tests")
        printing_checked, requests_checked = validate_printing_gate(recognizer_root, set_id, frontend_root)

        sheet_checked = False
        print("Stage 5/5 — Inventory Sheet read-back")
        if args.sheet_snapshot:
            if not validate_sheet_snapshot(recognizer_root, set_id, args.sheet_snapshot.resolve(), apps_script_root):
                print("\nPROMOTION GATE: FAIL")
                print("PRODUCTION STATUS: NOT DEPLOYED")
                return 1
            sheet_checked = True
        else:
            print("Google Sheet read-back skipped; provide --sheet-snapshot when staging has been rendered.")

        promotion_ready = print_gate(
            set_id,
            manifest,
            args.build_library,
            sheet_checked,
            frontend_root is not None and apps_script_root is not None,
            printing_checked,
            requests_checked,
        )
        return 0 if promotion_ready else 3

    except Exception as error:
        print("FAIL:", error, file=sys.stderr)
        print("PROMOTION GATE: FAIL")
        print("PRODUCTION STATUS: NOT DEPLOYED")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

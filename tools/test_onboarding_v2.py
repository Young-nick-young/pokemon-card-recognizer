"""Synthetic onboarding fixtures. Never use them as real catalogue evidence."""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/"tools"))
from create_set import generate, ScaffoldError, normalize_definition, build_schema_files
from variant_evidence import EvidenceError, VARIANTS, validate_evidence, validate_projection, validate_snapshot_cells
from validate_inventory_sheet_v2 import validate_plan
from onboard_set import validate_printing_gate, validate_sheet_snapshot, print_gate, main, read_json

SET_ID="onboarding-fixture"
SOURCE_A={"url":"https://example.org/fixture","locator":"Synthetic card list for unit tests only","access":"public-free"}
SOURCE_B={"url":"https://example.net/fixture","locator":"Synthetic second list for unit tests only","access":"public-free"}

def fixtures():
    choices=[["normal","reverse-holo"],["holo","other"],["normal","reverse-holo","holo"],["holo","other"]]
    names=["Fixture Common","Fixture Pokémon ex","Fixture Rare","Fixture Illustration"]
    rarities=["Common","Double Rare","Rare","Illustration Rare"]
    definition={"name":"Onboarding Fixture","set_id":SET_ID,"series":"Fixture",
        "display_code":"ZZT","official_code":"ZZ99","dataset_id":"zzt99","expected_cards":4,
        "denominator":3,"spreadsheet_id":"synthetic-spreadsheet-id","script_url":"https://example.org/script",
        "cards":[{"number":i,"name":name,"rarity":rarity,"card_type":"Pokémon",
            "reference_image":f"https://example.org/images/{i}.png","inventory_variants":variants,
            "variants":variants} for i,(name,rarity,variants) in enumerate(zip(names,rarities,choices),1)]}
    evidence={"evidenceVersion":1,"setId":SET_ID,"reviewedOn":date.today().isoformat(),
        "reviewer":"synthetic unit test only","scope":"english-standard-size","catalogueSources":[SOURCE_A,SOURCE_B],
        "cards":[{"cardId":f"zzt-{i:03d}","number":f"{i:03d}/003","name":name,
            "language":"en","size":"standard","variants":{
                v:{"status":"confirmed" if v in variants else "deferred" if i==1 and v=="other" else "not-listed",
                    "note":"Synthetic evidence decision for testing", "sources":[SOURCE_A]}
                for v in VARIANTS}}
            for i,(name,variants) in enumerate(zip(names,choices),1)]}
    return definition,evidence

def save(path,value):
    path.write_text(json.dumps(value,indent=2),encoding="utf-8")

class OnboardingV2(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/"recognizer"
        self.root.mkdir()
        for file in ("main.py","schema_v1_builds.json"):
            shutil.copyfile(ROOT/file,self.root/file)
        self.front=Path(self.tmp.name)/"frontend"
        self.apps=Path(self.tmp.name)/"apps"
        self.definition,self.evidence=fixtures()
        self.definition_path=Path(self.tmp.name)/"definition.json"
        self.evidence_path=Path(self.tmp.name)/"evidence.json"
        save(self.definition_path,self.definition)
        save(self.evidence_path,self.evidence)
        self.package=self.root/"sets"/"onboarding_fixture"

    def scaffold(self, full_frontend=False):
        if full_frontend:
            source=Path(os.environ["ONBOARDING_FRONTEND_FIXTURE"])
            for name in ("index.html","js/app.js","js/schema-v1-adapter.js","js/inventory-request.js"):
                target=self.front/name
                target.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(source/name,target)
        generate(self.definition_path,self.root,self.front if full_frontend else None,
                 self.apps if full_frontend else None,variant_evidence_path=self.evidence_path)
        if not full_frontend:
            self.apps=self.root/"generated"/SET_ID/"apps_script"
        return tuple(read_json(self.package/name) for name in ("manifest.json","cards.json","inventory_metadata.json","inventory_sheet_plan.json"))

    def test_missing_evidence_blocks_before_any_write(self):
        with self.assertRaises(ScaffoldError):
            generate(self.definition_path,self.root)
        self.assertFalse(self.package.exists())
        self.assertEqual(main(["--definition",str(self.definition_path),"--recognizer-root",str(self.root)]),3)
        self.assertFalse(self.package.exists())

    def test_bad_evidence_blocks_before_any_write(self):
        for corruption in ("missing_card","duplicate_card","unverified_choice","source_missing","wrong_number","jumbo","wrong_set","single_catalogue"):
            with self.subTest(corruption=corruption):
                evidence=copy.deepcopy(self.evidence)
                if corruption=="missing_card": evidence["cards"].pop()
                if corruption=="duplicate_card": evidence["cards"].append(copy.deepcopy(evidence["cards"][0]))
                if corruption=="unverified_choice": evidence["cards"][1]["variants"]["other"]["status"]="deferred"
                if corruption=="source_missing": evidence["cards"][1]["variants"]["other"]["sources"]=[]
                if corruption=="wrong_number": evidence["cards"][0]["number"]="002/003"
                if corruption=="jumbo": evidence["cards"][0]["size"]="jumbo"
                if corruption=="wrong_set": evidence["setId"]="wrong-set"
                if corruption=="single_catalogue": evidence["catalogueSources"]=[SOURCE_A,SOURCE_A]
                save(self.evidence_path,evidence)
                with self.assertRaises(EvidenceError):
                    generate(self.definition_path,self.root,variant_evidence_path=self.evidence_path)
                self.assertFalse(self.package.exists())

    def test_missing_explicit_choices_no_rarity_guess(self):
        self.definition["cards"][1].pop("inventory_variants")
        save(self.definition_path,self.definition)
        with self.assertRaises(ScaffoldError):
            generate(self.definition_path,self.root,variant_evidence_path=self.evidence_path)
        self.assertFalse(self.package.exists())

    def test_mirror_and_mapping_drift_block_before_writes(self):
        original=copy.deepcopy(self.definition)
        self.definition["cards"][1]["variants"]=list(VARIANTS)
        save(self.definition_path,self.definition)
        with self.assertRaises(ScaffoldError):
            generate(self.definition_path,self.root,variant_evidence_path=self.evidence_path)
        self.assertFalse(self.package.exists())
        self.definition=original
        self.definition["variants"]=[
            {"variantId":v,"label":label,"inventoryKey":key}
            for v,label,key in (("normal","Normal","normal"),("reverse-holo","Reverse Holo","reverse"),("holo","Holo","other"),("other","Other","holo"))
        ]
        save(self.definition_path,self.definition)
        with self.assertRaises(EvidenceError):
            generate(self.definition_path,self.root,variant_evidence_path=self.evidence_path)
        self.assertFalse(self.package.exists())

    def test_real_scaffold_sheet_and_public_projection(self):
        manifest,cat,meta,plan=self.scaffold()
        self.assertEqual(meta["cards"][1]["inventoryVariants"],["holo","other"])
        self.assertEqual(meta["cards"][3]["inventoryVariants"],["holo","other"])
        self.assertEqual(cat["cards"][1]["variants"],["holo","other"])
        self.assertEqual(plan["rows"][1]["values"]["otherQty"],0)
        self.assertIsNone(plan["rows"][1]["values"]["normalQty"])
        self.assertEqual(validate_plan(plan),[])
        self.assertEqual(validate_printing_gate(self.root,SET_ID,None),(True,False))
        # A stale or tampered public package must fail, even if count/IDs match.
        import importlib.util
        spec=importlib.util.spec_from_file_location("fixture_public",self.package/"public_package.py")
        mod=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        package=mod.build_public_package(self.package)
        self.assertEqual(package["cards"][1]["variants"],["holo","other"])
        bad=copy.deepcopy(package)
        bad["variants"][2]["inventoryKey"]="other"
        with self.assertRaises(EvidenceError): validate_projection(manifest,cat,meta,bad,plan)
        bad=copy.deepcopy(package)
        bad["cards"][1]["variants"]=list(VARIANTS)
        with self.assertRaises(EvidenceError): validate_projection(manifest,cat,meta,bad,plan)
        bad_plan=copy.deepcopy(plan)
        bad_plan["rows"][1]["values"]["otherQty"]=None
        with self.assertRaises(EvidenceError): validate_projection(manifest,cat,meta,package,bad_plan)
        bad_plan=copy.deepcopy(plan)
        bad_plan["rows"][1]["values"]["normalQty"]=0
        with self.assertRaises(EvidenceError): validate_projection(manifest,cat,meta,package,bad_plan)
        bad_plan=copy.deepcopy(plan)
        bad_plan["rows"][1]["row"]+=1
        with self.assertRaises(EvidenceError): validate_projection(manifest,cat,meta,package,bad_plan)

    def test_live_readback_destination_and_values(self):
        _,_,_,plan=self.scaffold()
        snap={"source":"live-readback","spreadsheetId":"synthetic-spreadsheet-id","sheetName":plan["sheetName"],
              "sheetId":123,"capturedAt":datetime.now(timezone.utc).isoformat(),
              "freezeRows":plan["freezeRows"],"logoRange":plan["logoRange"],"headers":[c["header"] for c in plan["columns"]],
              "columnWidths":[c["widthPx"] for c in plan["columns"]],"rowHeights":plan["rowHeights"],
              "summaryBoxes":plan["summaryBoxes"],"rows":copy.deepcopy(plan["rows"])}
        path=Path(self.tmp.name)/"snapshot.json"
        save(path,snap)
        self.assertTrue(validate_sheet_snapshot(self.root,SET_ID,path,self.apps))
        for key,value in (("spreadsheetId","wrong"),("sheetName","wrong"),("source","generated-plan"),("sheetId",None),("capturedAt","bad")):
            wrong=copy.deepcopy(snap); wrong[key]=value; save(path,wrong)
            with self.subTest(key=key),self.assertRaises(EvidenceError):
                validate_sheet_snapshot(self.root,SET_ID,path,self.apps)
        for key,value in (("otherQty",None),("normalQty",0),("holoQty",True),("totalFormula","=0"),("compatibilityCardId","wrong")):
            wrong=copy.deepcopy(snap); wrong["rows"][1]["values"][key]=value; save(path,wrong)
            with self.subTest(key=key):
                if key=="compatibilityCardId":
                    self.assertFalse(validate_sheet_snapshot(self.root,SET_ID,path,self.apps))
                else:
                    with self.assertRaises(EvidenceError): validate_sheet_snapshot(self.root,SET_ID,path,self.apps)

    def test_every_gate_required(self):
        manifest={"catalogue":{"expectedRecords":4}}
        self.assertTrue(print_gate(SET_ID,manifest,True,True,True,True,True))
        for i in range(5):
            gates=[True]*5; gates[i]=False
            self.assertFalse(print_gate(SET_ID,manifest,*gates))

    @unittest.skipUnless(os.environ.get("ONBOARDING_FRONTEND_FIXTURE"),"real frontend checkout required")
    def test_actual_frontend_candidate(self):
        self.scaffold(full_frontend=True)
        self.assertEqual(validate_printing_gate(self.root,SET_ID,self.front),(True,True))
        # Deliberately break actual selector: gate must stop on invalid display.
        app=self.front/"js/app.js"
        source=app.read_text()
        app.write_text(source.replace("function getVariantsForCard(","function removedVariantSelector("))
        with self.assertRaises(subprocess.CalledProcessError):
            validate_printing_gate(self.root,SET_ID,self.front)

if __name__=="__main__":
    unittest.main(verbosity=2)

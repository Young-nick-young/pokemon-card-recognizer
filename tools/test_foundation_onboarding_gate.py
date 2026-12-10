"""Test the V3 structural gate with a real catalogue, synthetic destinations."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from foundation_onboarding_gate import check_foundation, main

ROOT = Path(__file__).resolve().parents[1]

class GateTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.apps = self.base / "apps"
        self.front = self.base / "front"
        self.apps.mkdir()
        (self.front / "js").mkdir(parents=True)
        self.sid = "delta-reign"
        p = ROOT / "sets/delta_reign"
        data = (p / "cards.json").read_bytes()
        cards = json.loads(data)["cards"]
        meta = json.loads((p / "inventory_metadata.json").read_text())["cards"]
        cols = {"normal":6,"reverse-holo":7,"holo":8,"other":9}
        masks = "".join(format(sum(1 << (cols[v]-6) for v in m["inventoryVariants"]),"x") for m in meta)
        headers = ["fixture header " + str(i) for i in range(17)]
        self.snapshot = {"source":"live-readback","spreadsheetId":"fixture","sheetId":123,"sheetName":"ME:6","freezeRows":12,"headers":headers}
        self.registry = {"workbookId":"fixture","sets":[{"setId":self.sid,"prefix":"DLR","count":len(cards),"gid":123,"title":"ME:6","headerRow":12,"startRow":13,"frozenRows":12,"idColumn":17,"headers":headers,"quantityColumns":cols,"collectorOverrides":{},"special":{"readApi":"cards"}}]}
        self.authority = {self.sid:{"blob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),"count":len(cards),"allowed":sum(int(v,16).bit_count() for v in masks),"masks":masks}}
        self.write_sources()

    def write_sources(self):
        (self.apps/"InventoryDestinations.gs").write_text("const FOUNDATION_V19_REGISTRY = "+json.dumps(self.registry)+";")
        (self.apps/"InventoryTransactions.gs").write_text("const F10_ELIGIBILITY = Object.freeze(Object.fromEntries(Object.entries("+json.dumps(self.authority)+"))); function inventoryTxStatus_(config,params){return \"f09-status-v1\";}")
        (self.apps/"ScannerAPI.gs").write_text('const registry = {"delta-reign": true}; if (api === "transactionStatus") return inventoryTxStatus_(config,params);')
        (self.front/"js/inventory.js").write_text('function usesF09InventoryProtocol(setId){return ["delta-reign"].includes(setId);} function matchesF09Receipt(p,r){} sendQuantityRequest(p.target,p.delta,p.tx,p.endpoint,"transactionStatus"); sendQuantityRequest(p.target,p.delta,p.tx,p.endpoint,"changeQuantity");')

    def check(self):
        return check_foundation(ROOT,self.front,self.apps,self.snapshot,self.sid)

    def test_real_catalogue(self):
        self.assertEqual(self.check(),141)
        self.assertEqual(self.authority[self.sid]["allowed"],233)

    def test_wrong_numeric_gid(self):
        self.snapshot["sheetId"] = 124
        with self.assertRaisesRegex(ValueError,"numeric gid"):
            self.check()

    def test_wrong_workbook(self):
        self.snapshot["spreadsheetId"] = "other"
        with self.assertRaisesRegex(ValueError,"Workbook"):
            self.check()

    def test_duplicate_destination(self):
        d = copy.deepcopy(self.registry["sets"][0]);d["setId"]="other"
        self.registry["sets"].append(d);self.write_sources()
        with self.assertRaisesRegex(ValueError,"Duplicate registry"):
            self.check()

    def test_reserved_destination(self):
        self.registry["sets"][0]["special"]["journalGid"]=123
        self.write_sources()
        with self.assertRaisesRegex(ValueError,"reserved"):
            self.check()

    def test_wrong_mask(self):
        a=self.authority[self.sid]
        a["masks"]="0"+a["masks"][1:];self.write_sources()
        with self.assertRaisesRegex(ValueError,"eligibility"):
            self.check()

    def test_wrong_blob(self):
        self.authority[self.sid]["blob"]="0"*40;self.write_sources()
        with self.assertRaisesRegex(ValueError,"eligibility"):
            self.check()

    def test_configuration_driven_protocol(self):
        cfg = self.front/"js/sets"
        cfg.mkdir()
        (cfg/(self.sid+".js")).write_text('const x = {id: "delta-reign", inventoryProtocol: "f09"};')
        p = self.front/"js/inventory.js"
        p.write_text(p.read_text().replace('["delta-reign"].includes(setId)','window.SetRegistry.get(setId)?.inventoryProtocol === "f09"'))
        p = self.apps/"ScannerAPI.gs"
        p.write_text(p.read_text().replace('const registry = {"delta-reign": true};','function route(){const matches = FOUNDATION_V19_REGISTRY.sets.filter(c => c.setId === setId);return () => standardInventoryConfig_(setId);}'))
        self.assertEqual(self.check(),141)
        (cfg/(self.sid+".js")).write_text('const x = {id: "delta-reign", inventoryProtocol: "legacy"};')
        with self.assertRaisesRegex(ValueError,"F09"):
            self.check()

    def test_missing_f09(self):
        (self.front/"js/inventory.js").write_text('function usesF09InventoryProtocol(setId){return ["other"].includes(setId);}')
        with self.assertRaisesRegex(ValueError,"F09"):
            self.check()

    def test_missing_recovery_backend(self):
        (self.apps/"ScannerAPI.gs").write_text('const registry = {"delta-reign": true};')
        with self.assertRaisesRegex(ValueError,"status route"):
            self.check()

    def test_missing_recovery_client(self):
        (self.front/"js/inventory.js").write_text('function usesF09InventoryProtocol(setId){return ["delta-reign"].includes(setId);}')
        with self.assertRaisesRegex(ValueError,"recovery client"):
            self.check()

    def test_non_live_snapshot(self):
        self.snapshot["source"]="generated"
        with self.assertRaisesRegex(ValueError,"readback"):
            self.check()

    def test_wrapper_blocks_on_v2_or_shared_regression(self):
        p=self.base/"snapshot.json";p.write_text(json.dumps(self.snapshot))
        argv=["gate","--set",self.sid,"--recognizer-root",str(ROOT),"--frontend-root",str(self.front),"--apps-script-root",str(self.apps),"--sheet-snapshot",str(p)]
        from subprocess import CompletedProcess
        for results,expected,calls in [([0,0],0,2),([3],1,1),([0,1],1,2)]:
            with patch("sys.argv",argv),patch("foundation_onboarding_gate.subprocess.run",side_effect=[CompletedProcess([],r) for r in results]) as run:
                self.assertEqual(main(),expected)
                self.assertEqual(run.call_count,calls)
                self.assertIn("onboard_set.py"," ".join(run.call_args_list[0].args[0]))
                if calls==2:
                    self.assertIn("validate_inventory_readonly.py"," ".join(run.call_args_list[1].args[0]))

if __name__=="__main__":
    unittest.main()

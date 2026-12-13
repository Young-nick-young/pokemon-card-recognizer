import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from create_set import register_frontend, ScaffoldError
from foundation_visual import visual_spec, format_requests, validate_native_visual

class FoundationOnboardingTests(unittest.TestCase):
    def test_legacy_registration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/"index.html"
            p.write_text('<script src="./js/set-selector.js"></script>')
            register_frontend(root,{"set_id":"test-set"})
            self.assertIn('./js/sets/test-set.js',p.read_text())
            with self.assertRaises(ScaffoldError):
                register_frontend(root,{"set_id":"test-set"})

    def test_versioned_registration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/"index.html"
            p.write_text('<script src="./js/set-selector.js?v=abc"></script>')
            worker=root/"service-worker.js"
            worker.write_text('const VERSIONED_ASSETS = ["./js/set-selector.js?v=abc"];')
            register_frontend(root,{"set_id":"test-set"})
            self.assertIn('./js/sets/test-set.js?v=abc',p.read_text())
            self.assertIn('./js/sets/test-set.js?v=abc',worker.read_text())

    def test_cache_mismatch_stops(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            p=root/"index.html"
            old='<script src="./js/set-selector.js?v=abc"></script>'
            p.write_text(old)
            worker=root/"service-worker.js"
            worker.write_text('const VERSIONED_ASSETS = [];')
            with self.assertRaises(ScaffoldError):
                register_frontend(root,{"set_id":"test-set"})
            self.assertEqual(p.read_text(),old)

    def test_visual_layout_guard_and_body_preservation(self):
        plan={"headerRow":12,"startRow":13,"endRow":14,"rows":[{},{}],
              "columns":[{"widthPx":100} for _ in range(17)],
              "setId":"test-set","sheetName":"TEST:1",
              "rowHeights":{"top":{"start":1,"end":11,"pixelSize":21},"header":{"row":12,"pixelSize":42},"body":{"start":13,"end":14,"pixelSize":96}}}
        spec=visual_spec(plan,"Test Set","TEST")
        req=format_requests(spec,42,new_tab_verified=True,summary_empty=True,existing_rule_count=0)
        print("VISUAL_FIXTURE_JSON="+json.dumps(req,separators=(",",":")))
        native=json.loads((Path(__file__).parent/"fixtures"/"shared_foundation_visual_readback.json").read_text())
        self.assertEqual(validate_native_visual(spec,native),[])
        import copy
        bad=copy.deepcopy(native)
        bad["visualReadback"]["metadata"]["sheets"][0]["conditionalFormats"][0]["booleanRule"]["condition"]["values"][0]["userEnteredValue"]="=TRUE"
        self.assertIn("Quantity rule formula mismatch",validate_native_visual(spec,bad))
        self.assertTrue(validate_native_visual(spec,{"spreadsheetId":"synthetic-fixture","sheetId":42}))
        self.assertEqual(len(spec["summaries"]),8)
        self.assertEqual(spec["summaries"][0][3],"=COUNTA(Q13:Q14)")
        writes=[r["updateCells"] for r in req if "updateCells" in r]
        self.assertEqual(len(writes),18)
        self.assertTrue(all(r["start"]["rowIndex"]<11 and r["start"]["sheetId"]==42 for r in writes))
        rules=[r["addConditionalFormatRule"]["rule"] for r in req if "addConditionalFormatRule" in r]
        self.assertEqual(len(rules),3)
        self.assertTrue(all(r["ranges"]==[{"sheetId":42,"startRowIndex":12,"endRowIndex":14,"startColumnIndex":5,"endColumnIndex":9}] for r in rules))
        for bad in [dict(new_tab_verified=False,summary_empty=True,existing_rule_count=0),dict(new_tab_verified=True,summary_empty=False,existing_rule_count=0),dict(new_tab_verified=True,summary_empty=True,existing_rule_count=1)]:
            with self.assertRaises(ValueError):
                format_requests(spec,42,**bad)

if __name__=="__main__":
    unittest.main()

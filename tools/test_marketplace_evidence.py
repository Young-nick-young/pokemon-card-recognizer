import unittest
from cardmarket_catalogue_evidence import reconcile
from combine_printing_evidence import combine

CAT={"cards":[{"cardId":"test-001","name":"Test A","number":{"sortKey":1}},{"cardId":"test-002","name":"Test B","number":{"sortKey":2}}]}
PRODUCTS={"products":[{"idProduct":11,"idCategory":51,"idExpansion":7,"name":"Test A"},{"idProduct":12,"idCategory":51,"idExpansion":7,"name":"Test B"},{"idProduct":13,"idCategory":51,"idExpansion":7,"name":"Test A Jumbo"},{"idProduct":14,"idCategory":51,"idExpansion":8,"name":"Test A"}]}
LINKS=[{"cardId":"test-001","productId":11,"productName":"Test A","reviewed":True,"evidence":"fixture"}]
def discovery(source,variants):
    return {"source":source,"status":"REVIEW_REQUIRED","language":"en","card_count":2,"cards":[{"number":1,"name":"Test A","standard_variants":variants},{"number":2,"name":"Test B","standard_variants":["holo"]}]}
class EvidenceTests(unittest.TestCase):
    def test_cardmarket(self):
        r=reconcile(PRODUCTS,CAT,LINKS,[7])
        self.assertEqual(r["excluded_jumbo"],1)
        self.assertEqual(len(r["review"]),1)
        self.assertEqual(r["matches"][0]["standard_variant_evidence"],[])
        self.assertEqual(r["missing_marketplace_card_ids"],["test-002"])
    def test_wrong_scope(self):
        with self.assertRaises(ValueError):
            reconcile(PRODUCTS,CAT,[{**LINKS[0],"productId":14}],[7])
    def test_stale_label(self):
        with self.assertRaises(ValueError):
            reconcile(PRODUCTS,CAT,[{**LINKS[0],"productName":"Changed"}],[7])
    def test_disagreement(self):
        r=combine(CAT,[discovery("TCGdex API v2",["normal"]),discovery("user-supplied treatment CSV",["holo"])],[reconcile(PRODUCTS,CAT,LINKS,[7])])
        self.assertEqual(r["cards_with_conflicts"],1)
        self.assertEqual(r["cards"][0]["observed_variants"],["holo","normal"])
        self.assertFalse(r["exclusive_printings_verified"])
    def test_no_negative_inference(self):
        r=combine(CAT,[discovery("TCGdex API v2",["normal"])],[reconcile(PRODUCTS,CAT,LINKS,[7])])
        self.assertEqual(r["cards_with_conflicts"],0)
        self.assertEqual(r["cards"][0]["status"],"REVIEW_REQUIRED")
        self.assertEqual(r["cards"][1]["observed_variants"],["holo"])
    def test_duplicate_family(self):
        d=discovery("TCGdex API v2",["normal"])
        with self.assertRaises(ValueError): combine(CAT,[d,d],[])
    def test_wrong_identity(self):
        d=discovery("TCGdex API v2",["normal"])
        d["cards"][0]["name"]="Wrong"
        with self.assertRaises(ValueError): combine(CAT,[d],[])
    def test_marketplace_positive(self):
        m={"status":"REVIEW_REQUIRED","source":"local TCGCSV products/prices export","matches":[{"cardId":"test-001","productId":123,"standard_variant_evidence":["reverse-holo"],"unmapped_subtypes":["Unknown"]}],"review":[]}
        r=combine(CAT,[discovery("TCGdex API v2",["normal"])],[m])
        self.assertIn("positive_evidence_outside_declared_flags",r["cards"][0]["issues"])
        self.assertIn("tcgplayer:unmapped_subtypes",r["cards"][0]["issues"])
if __name__=="__main__":
    unittest.main()

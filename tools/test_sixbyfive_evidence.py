import copy
import unittest
from sixbyfive_tcgplayer_evidence import parse

def fixture():
    product={"productId":1,"name":"Test - 001 (Staff)","rarity":"Promo","printings":["Holofoil"]}
    return {"meta":{"tool":"sbf-tcgplayer-set-exporter","version":"2.0.0","source":"tcgcsv.com (TCGPlayer mirror)","groupKey":"MEP","groupId":24451,"exportedAt":"2026-11-25T05:10:22.986Z"},"stats":{"mergedKeys":1},"byCardId":{"MEP-001":{"cardId":"MEP-001","ids":{"base":[],"additional":[],"tcgplayer":[1]},"tcgplayerProducts":[product],"sources":[{"productId":1,"name":product["name"]}]}}}
class SixByFiveTests(unittest.TestCase):
    def test_import(self):
        r=parse(fixture(),"MEP",24451)
        self.assertEqual(r["product_count"],1)
        self.assertEqual(r["records"][0]["standard_variant_evidence"],["holo"])
        self.assertIn("Staff",r["records"][0]["name"])
        self.assertFalse(r["exclusive_printings_verified"])
    def test_group_mismatch(self):
        with self.assertRaises(ValueError):parse(fixture(),"MEP",1)
    def test_jumbo(self):
        p=fixture();r=p["byCardId"]["MEP-001"]
        r["tcgplayerProducts"][0]["name"]="Test Jumbo";r["sources"][0]["name"]="Test Jumbo"
        result=parse(p,"MEP",24451)
        self.assertEqual(result["card_count"],0)
        self.assertEqual(len(result["excluded_jumbo"]),1)
    def test_unknown_finish(self):
        p=fixture();p["byCardId"]["MEP-001"]["tcgplayerProducts"][0]["printings"]=["Unknown"]
        r=parse(p,"MEP",24451)
        self.assertEqual(r["records"][0]["standard_variant_evidence"],[])
        self.assertEqual(r["records"][0]["unmapped_subtypes"],["Unknown"])
    def test_id_mismatch(self):
        p=fixture();p["byCardId"]["MEP-001"]["ids"]["tcgplayer"]=[2]
        with self.assertRaises(ValueError):parse(p,"MEP",24451)
if __name__=="__main__":unittest.main()

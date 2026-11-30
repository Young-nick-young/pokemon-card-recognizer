import unittest
from plan_living_promo_inventory import plan
from living_promo_runtime import build_runtime,recognition_metadata,resolve_matches,resolve_inventory_target
from test_living_promo_inventory import card,printing,state

def image_card(n):
    return {**card(n),"reference_image":f"https://example.invalid/{n}.png"}

class RuntimeTests(unittest.TestCase):
    def test_sparse_mapping_and_late_insert(self):
        old=plan(state([],[]),state([image_card(1),image_card(120)],[printing(1),printing(120)]))
        new=plan(old,state([image_card(1),image_card(118),image_card(120)],[printing(1),printing(1,"staff"),printing(118),printing(120)]))
        cards,p=build_runtime(new)
        self.assertEqual(set(recognition_metadata(cards)),{1,118,120})
        self.assertEqual(cards[120]["cardRow"],14)
        self.assertEqual(cards[118]["cardRow"],15)
        self.assertEqual(p["mep-120:holo"]["inventoryRow"],14)
        self.assertEqual(p["mep-001:staff"]["inventoryRow"],15)
        r=resolve_matches({"status":"matched","set_id":"mega-evolution-promos","confident":True,"best_match":{"number":1},"top_matches":[{"number":1,"score":300}]},cards)
        self.assertFalse(r["automaticPrinting"])
        self.assertEqual(len(r["cards"][0]["card"]["printings"]),2)
        self.assertEqual(resolve_inventory_target(cards,p,"mep-001","mep-001:staff","mep-001:staff")["row"],15)
        with self.assertRaises(ValueError):resolve_inventory_target(cards,p,"mep-120","mep-001:staff","mep-001:staff")
        with self.assertRaises(ValueError):resolve_inventory_target(cards,p,"mep-001","mep-001:staff","mep-001:holo")
    def test_unknown_match(self):
        cards,p=build_runtime(plan(state([],[]),state([image_card(1)],[printing(1)])))
        with self.assertRaises(ValueError):resolve_matches({"status":"matched","set_id":"mega-evolution-promos","best_match":{"number":120},"top_matches":[{"number":120,"score":300}]},cards)
    def test_wrong_set(self):
        with self.assertRaises(ValueError):resolve_matches({"status":"matched","set_id":"perfect-order"}, {})
    def test_missing_reference(self):
        with self.assertRaises(ValueError):build_runtime(plan(state([],[]),state([card(1)],[printing(1)])))
if __name__=="__main__":unittest.main()

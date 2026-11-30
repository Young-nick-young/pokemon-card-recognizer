import unittest
from plan_living_promo_inventory import plan

def card(n):
    return {"card_id":f"mep-{n:03}","name":f"Test {n}","reviewed":True,"release_status":"released","size":"standard","evidence":["fixture"]}
def printing(n,key="holo"):
    return {**card(n),"printing_key":key,"finish":"holo"}
def state(cards,printings):
    return {"set_id":"mega-evolution-promos","status":"REVIEWED_INPUT","cards":cards,"printings":printings}
class PromoTests(unittest.TestCase):
    def test_insert_gap_without_moving_rows(self):
        old=plan(state([],[]),state([card(1),card(3)],[printing(1),printing(3)]))
        new=plan(old,state([card(1),card(2),card(3)],[printing(1),printing(2),printing(3),printing(1,"staff")]))
        self.assertEqual([(r["card_id"],r["row"]) for r in new["cards"]],[("mep-001",13),("mep-003",14),("mep-002",15)])
        self.assertEqual(new["printings"][:2],old["printings"])
        self.assertEqual(new["appended_printings"],["mep-001:staff","mep-002:holo"])
    def test_removal_blocked(self):
        old=plan(state([],[]),state([card(1)],[printing(1)]))
        with self.assertRaises(ValueError):plan(old,state([],[]))
    def test_future_blocked(self):
        with self.assertRaises(ValueError):plan(state([],[]),state([{**card(1),"release_status":"announced"}],[printing(1)]))
    def test_jumbo_blocked(self):
        with self.assertRaises(ValueError):plan(state([],[]),state([{**card(1),"size":"jumbo"}],[printing(1)]))
    def test_relabel_blocked(self):
        old=plan(state([],[]),state([card(1)],[printing(1)]))
        with self.assertRaises(ValueError):plan(old,state([card(1)],[{**printing(1),"finish":"normal"}]))
    def test_unknown_finish_blocked(self):
        with self.assertRaises(ValueError):plan(state([],[]),state([card(1)],[{**printing(1),"finish":"unknown"}]))
if __name__=="__main__":unittest.main()

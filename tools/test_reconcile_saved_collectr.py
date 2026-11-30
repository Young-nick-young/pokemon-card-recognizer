import unittest
from reconcile_saved_collectr import reconcile,extract_saved_page
from test_sixbyfive_evidence import fixture

def row(pid,name,number,finish):
    image=f'<img src="./files/product_{pid}.jpg">' if pid else '<img src="./files/sealed.jpg">'
    return f'<div class="product-card sample">{image}<span class="mt-3 text-lg mb-1 leading-tight font-bold line-clamp-2 text-card-foreground">{name}</span><span class="text-xs">•</span><span>{number}</span><span class="mt-0.5 text-xs sm:text-sm text-muted-foreground">{finish}</span><div class="flex flex-row flex-wrap justify-between items-center mt-auto"></div></div>'
class CollectrTests(unittest.TestCase):
    def test_match(self):
        r=reconcile(fixture(),row(1,"Test Staff","001","Holofoil"))
        self.assertEqual(r["matched_product_count"],1)
        self.assertEqual(r["products_with_issues"],0)
        self.assertFalse(r["source_independence_verified"])
    def test_finish_conflict(self):
        r=reconcile(fixture(),row(1,"Test Staff","001","Normal"))
        self.assertIn("finish_conflict",r["records"][0]["issues"])
    def test_unknown_finish(self):
        p=fixture();p["byCardId"]["MEP-001"]["tcgplayerProducts"][0]["printings"]=[]
        r=reconcile(p,row(1,"Test Staff","001","Normal"))
        self.assertIn("missing_export_finish",r["records"][0]["issues"])
    def test_exclusions(self):
        r=reconcile(fixture(),row(1,"Test Staff","001","Holofoil")+row(None,"Test [Sealed]","001","Holofoil")+row(2,"Test","133/132","Holofoil")+row(3,"Test Jumbo","001","Holofoil"))
        self.assertEqual([x["reason"] for x in r["collectr_extras"]],["sealed_product_not_new_printing","outside_number_namespace","jumbo_excluded"])
    def test_duplicate(self):
        with self.assertRaises(ValueError):extract_saved_page(row(1,"Test","001","Holofoil")*2)
    def test_layout_change(self):
        with self.assertRaises(ValueError):extract_saved_page('<div class="product-card bad"></div>')
if __name__=="__main__":unittest.main()

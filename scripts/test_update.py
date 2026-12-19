import unittest
import update
class CollectorTests(unittest.TestCase):
    def test_dedup(self):
        item={"id":"repo:1","categories":["AI"],"useCases":[]}
        events={}
        self.assertTrue(update.merge_event(events,item))
        self.assertFalse(update.merge_event(events,{"id":"repo:1","categories":["HPC"]}))
        self.assertEqual(events["repo:1"]["categories"],["AI","HPC"])
    def test_score(self):
        self.assertLessEqual(update.score({"stargazers_count":1000000,"license":{"spdx_id":"MIT"}},list(update.CATEGORIES),True),100)
    def test_iso(self):
        self.assertEqual(update.parse(update.iso(update.NOW)),update.NOW)
if __name__=="__main__": unittest.main()

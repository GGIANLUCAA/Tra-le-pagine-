import unittest
from serpapi_reference import Hold, pilot, quota, references

def account(**changes):
    return {"account_status": "Active", "plan_monthly_price": 0,
            "searches_per_month": 250, "plan_searches_left": 200,
            "total_searches_left": 200, "this_hour_searches": 0,
            "account_rate_limit_per_hour": 50, "api_key": "fixture-only", **changes}

def response(*items):
    return {"search_metadata": {"status": "Success"}, "images_results": list(items)}

class SerpApiReferenceTests(unittest.TestCase):
    def test_quota_only_no_search_or_secret_output(self):
        calls = []
        def request(endpoint, key, params=None):
            calls.append(endpoint)
            return account()
        result = pilot("fixture", transport=request)
        self.assertEqual(calls, ["account.json"])
        self.assertEqual(result["search_requests"], 0)
        self.assertNotIn("api_key", result["quota"])

    def test_quota_holds(self):
        for changes in ({"plan_monthly_price": 5}, {"plan_monthly_price": None},
                        {"total_searches_left": 10}, {"plan_searches_left": 0},
                        {"this_hour_searches": 50}, {"account_status": "Suspended"},
                        {"total_searches_left": True}, {"account_rate_limit_per_hour": None}):
            with self.subTest(changes=changes):
                with self.assertRaises(Hold):
                    quota(account(**changes))

    def test_opt_in_and_one_call(self):
        calls = []
        def request(endpoint, key, params=None):
            calls.append(endpoint)
            if endpoint == "account.json":
                return account()
            self.assertEqual(params["engine"], "google_images")
            self.assertEqual(params["no_cache"], "false")
            return response({"title": "Painting", "link": "https://museum.example/art/1",
                             "original": "https://museum.example/image.jpg"})
        with self.assertRaises(Hold):
            pilot("fixture", "old women", transport=request)
        self.assertEqual(calls, ["account.json"])
        calls.clear()
        result = pilot("fixture", "old women", True, request)
        self.assertEqual(calls, ["account.json", "search.json"])
        self.assertEqual(result["search_requests"], 1)
        self.assertEqual(len(result["items"]), 1)
        item = result["items"][0]
        self.assertFalse(item["download_allowed"])
        self.assertIsNone(item["rights_evidence"])
        self.assertNotIn("image_url", item)
        self.assertEqual(item["publication_status"], "HOLD")

    def test_dedup_and_unsafe_urls(self):
        valid = {"title": "One", "link": "https://museum.example/work?secret=fixture#fragment"}
        rows = references(response(valid, valid,
            {"title": "Unsafe", "link": "javascript:alert(1)"},
            {"title": "Unsafe", "link": "https://user:pass@museum.example/x"},
            {"title": "Other", "link": "https://museum.example/work"}), "painting")
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(x["source_url"] == "https://museum.example/work" for x in rows))
        self.assertEqual(len({x["id"] for x in rows}), 2)

    def test_unconfirmed_and_bounded(self):
        with self.assertRaises(Hold):
            references({"search_metadata": {"status": "Error"}}, "painting")
        with self.assertRaises(Hold):
            references(response(), "painting", 21)
        with self.assertRaises(Hold):
            references({"search_metadata": {"status": "Success"}}, "painting")
        rows = references(response(*[{"title": str(i), "link": "https://museum.example/" + str(i)}
                                      for i in range(50)]), "painting")
        self.assertEqual(len(rows), 20)

    def test_hold_never_searches(self):
        calls = []
        def request(endpoint, key, params=None):
            calls.append(endpoint)
            return account(total_searches_left=0)
        with self.assertRaises(Hold):
            pilot("fixture", "painting", True, request)
        self.assertEqual(calls, ["account.json"])

if __name__ == "__main__":
    unittest.main()

import copy
import unittest

from verify_served_catalog import HINTS, SERVER_INFO_KEY, verify


class ServedCatalogTest(unittest.TestCase):
    def setUp(self):
        schema = {"type": "object", "properties": {}, "additionalProperties": False}
        self.tools = [
            {
                "name": name,
                "description": "Consulta agregada",
                "inputSchema": schema,
                "outputSchema": schema,
            }
            for name in ("inventory_value", "sales_summary")
        ]
        self.export = {
            "schemaVersion": 1,
            "status": "reviewed",
            "profile": "consulta",
            "tools": self.tools,
        }
        self.response = {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {
                "tools": [
                    {**copy.deepcopy(tool), "annotations": dict(HINTS)}
                    for tool in reversed(self.tools)
                ]
            },
        }

    def test_order_does_not_matter_in_each_profile(self):
        for profile in ("consulta", "operacao", "total"):
            with self.subTest(profile=profile):
                self.export["profile"] = profile
                self.assertEqual(verify(self.export, self.response, profile), 2)

    def test_preview_and_wrong_profile_are_not_release_evidence(self):
        with self.assertRaisesRegex(ValueError, "selected profile"):
            verify(self.export, self.response, "operacao")
        self.export["status"] = "unpublished_candidate"
        with self.assertRaisesRegex(ValueError, "reviewed export"):
            verify(self.export, self.response, "consulta")

    def test_incomplete_listing_and_outer_metadata_are_rejected(self):
        self.response["result"]["nextCursor"] = "another-page"
        with self.assertRaisesRegex(ValueError, "complete"):
            verify(self.export, self.response, "consulta")
        del self.response["result"]["nextCursor"]
        self.response["headers"] = {}
        with self.assertRaisesRegex(ValueError, "response body"):
            verify(self.export, self.response, "consulta")

    def test_extra_missing_and_duplicate_tools_are_rejected(self):
        tools = self.response["result"]["tools"]
        missing = tools.pop()
        with self.assertRaisesRegex(ValueError, "tool set"):
            verify(self.export, self.response, "consulta")
        tools.extend([missing, dict(missing, name="unreviewed_tool")])
        with self.assertRaisesRegex(ValueError, "tool set"):
            verify(self.export, self.response, "consulta")
        tools[-1] = missing
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            verify(self.export, self.response, "consulta")

    def test_contract_and_effect_drift_are_rejected(self):
        tool = self.response["result"]["tools"][0]
        for key, value in (
            ("description", "Outra"),
            ("outputSchema", {"type": "object"}),
        ):
            with self.subTest(key=key):
                original = tool[key]
                tool[key] = value
                with self.assertRaisesRegex(ValueError, "contract differs"):
                    verify(self.export, self.response, "consulta")
                tool[key] = original
        tool["annotations"]["openWorldHint"] = True
        with self.assertRaisesRegex(ValueError, "effect annotations"):
            verify(self.export, self.response, "consulta")
        tool["annotations"]["openWorldHint"] = 0
        with self.assertRaisesRegex(ValueError, "effect annotations"):
            verify(self.export, self.response, "consulta")

    def test_missing_output_schema_cannot_pass(self):
        del self.response["result"]["tools"][0]["outputSchema"]
        with self.assertRaisesRegex(ValueError, "tool fields"):
            verify(self.export, self.response, "consulta")

    def modern_result(self):
        self.response["result"].update(
            cacheScope="private",
            resultType="complete",
            ttlMs=0,
            _meta={SERVER_INFO_KEY: {"name": "Vend.AI fixture", "version": "1.0"}},
        )
        return self.response["result"]

    def test_accepts_exact_modern_complete_result(self):
        self.modern_result()
        self.assertEqual(verify(self.export, self.response, "consulta"), 2)

    def test_modern_listing_still_rejects_partial_or_cached_results(self):
        baseline = copy.deepcopy(self.modern_result())
        for update in (
            {"nextCursor": "another-page"},
            {"resultType": "delta"},
            {"cacheScope": "public"},
            {"ttlMs": 1},
            {"ttlMs": False},
        ):
            with self.subTest(update=update):
                self.response["result"] = {**baseline, **update}
                with self.assertRaisesRegex(ValueError, "complete"):
                    verify(self.export, self.response, "consulta")

    def test_modern_listing_still_rejects_unknown_metadata_and_drift(self):
        result = self.modern_result()
        result["_meta"]["unknown"] = {}
        with self.assertRaisesRegex(ValueError, "metadata"):
            verify(self.export, self.response, "consulta")
        del result["_meta"]["unknown"]
        result["tools"][0]["description"] = "Drift"
        with self.assertRaisesRegex(ValueError, "contract differs"):
            verify(self.export, self.response, "consulta")

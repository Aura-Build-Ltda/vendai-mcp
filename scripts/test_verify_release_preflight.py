"""Offline evidence gate; fixtures are synthetic and never represent real host acceptance."""

import json
import tempfile
import unittest
from pathlib import Path

from verify_release_preflight import preflight
from verify_served_catalog import HINTS, PROFILES, SERVER_INFO_KEY


def tool(name):
    return {
        "name": name,
        "description": "Synthetic test tool",
        "inputSchema": {"type": "object", "additionalProperties": False},
        "outputSchema": {"type": "object", "additionalProperties": False},
    }


class ReleasePreflightTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.evidence = root / "evidence"
        self.skills = root / "staged-skills"
        self.evidence.mkdir()
        self.doc = self.skills / "review-stock" / "SKILL.md"
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text("Consult stock_status.", encoding="utf-8")
        for profile in PROFILES:
            self.write_profile(profile, [tool("stock_status")])

    def write_profile(self, profile, tools):
        export = {
            "schemaVersion": 1,
            "status": "reviewed",
            "profile": profile,
            "tools": tools,
        }
        capture = {
            "jsonrpc": "2.0",
            "id": 7,
            "result": {"tools": [{**t, "annotations": HINTS} for t in tools]},
        }
        for suffix, body in (("export", export), ("tools-list", capture)):
            (self.evidence / f"{profile}.{suffix}.json").write_text(
                json.dumps(body), encoding="utf-8"
            )

    def test_reproducible_inventory_omits_raw_capture(self):
        result = preflight(self.evidence, self.skills)
        self.assertEqual(result, preflight(self.evidence, self.skills))
        self.assertEqual(result["status"], "offline_preflight")
        self.assertEqual(set(result["profiles"]), set(PROFILES))
        self.assertEqual(result["profiles"]["consulta"]["tools"], 1)
        self.assertEqual(result["skills"][0]["tools"], ["stock_status"])
        self.assertNotIn("annotations", json.dumps(result))

    def test_preflight_accepts_mixed_protocols_without_exporting_metadata(self):
        path = self.evidence / "total.tools-list.json"
        response = json.loads(path.read_text())
        response["result"].update(
            cacheScope="private",
            resultType="complete",
            ttlMs=0,
            _meta={SERVER_INFO_KEY: {"name": "local fixture", "version": "1.0"}},
        )
        path.write_text(json.dumps(response), encoding="utf-8")
        result = preflight(self.evidence, self.skills)
        self.assertEqual(result["profiles"]["total"]["tools"], 1)
        self.assertNotIn("local fixture", json.dumps(result))

    def test_missing_profile_stops_gate(self):
        (self.evidence / "operacao.tools-list.json").unlink()
        with self.assertRaisesRegex(ValueError, "Missing or unsafe evidence"):
            preflight(self.evidence, self.skills)

    def test_contract_drift_stops_gate(self):
        capture = self.evidence / "total.tools-list.json"
        response = json.loads(capture.read_text())
        response["result"]["tools"][0]["description"] = "Different output"
        capture.write_text(json.dumps(response), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "total: Served tool contract differs"):
            preflight(self.evidence, self.skills)

    def test_reference_must_exist_even_in_least_privileged_profile(self):
        self.write_profile("consulta", [tool("sales_report")])
        with self.assertRaisesRegex(ValueError, "not served in the consulta profile"):
            preflight(self.evidence, self.skills)

    def test_unexpected_skill_sidecar_stops_gate(self):
        (self.doc.parent / "private.txt").write_text(
            "Synthetic sidecar", encoding="utf-8"
        )
        with self.assertRaisesRegex(ValueError, "stage only the SKILL.md"):
            preflight(self.evidence, self.skills)

    def test_rejects_json_duplicate_keys(self):
        path = self.evidence / "total.export.json"
        original = path.read_text()
        path.write_text('{"profile":"consulta",' + original[1:], encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            preflight(self.evidence, self.skills)


if __name__ == "__main__":
    unittest.main()

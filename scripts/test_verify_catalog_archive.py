"""Synthetic fixtures for evidence provenance; these are not host acceptance."""

import io
import json
import stat
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from build_codex_lab import build
from verify_catalog_archive import PROFILES, digest, verify_archive
from verify_served_catalog import HINTS

CHECKOUT = "a" * 40


class CatalogArchiveTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.archive = root / "proof.zip"
        self.skills = root / "skills"
        doc = self.skills / "stock-review" / "SKILL.md"
        doc.parent.mkdir(parents=True)
        doc.write_text("Read stock_status.", encoding="utf-8")
        tool = {
            "name": "stock_status",
            "description": "Synthetic stock",
            "inputSchema": {"type": "object", "additionalProperties": False},
            "outputSchema": {"type": "object", "additionalProperties": False},
        }
        self.files = {}
        for profile in PROFILES:
            export = json.dumps(
                {"schemaVersion": 1, "status": "reviewed", "profile": profile, "tools": [tool]}
            ).encode()
            capture = json.dumps({
                "jsonrpc": "2.0", "id": 1, "result": {"tools": [{**tool, "annotations": HINTS}]}
            }).encode()
            self.files.update({
                f"{profile}.export.json": export,
                f"{profile}.tools-list.json": capture,
                f"{profile}.provenance.json": json.dumps({
                    "codexVersion": "0.172.0-alpha.2",
                    "exportSha256": digest(export),
                    "mcpProtocol": "2025-06-18",
                    "profile": profile,
                    "scope": "isolated_test_only",
                    "toolsListSha256": digest(capture),
                    "workflowCommit": CHECKOUT,
                }).encode(),
            })

    def write_archive(self, symlink=False):
        stream = io.BytesIO()
        with ZipFile(stream, "w") as zip_file:
            for name, raw in self.files.items():
                entry = ZipInfo(name)
                if symlink and name == "total.export.json":
                    entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                zip_file.writestr(entry, raw)
        data = stream.getvalue()
        self.archive.write_bytes(data)
        return digest(data)

    def run_check(self, pin=None, checkout=CHECKOUT, symlink=False):
        sha256 = self.write_archive(symlink)
        return verify_archive(self.archive, pin or sha256, checkout, self.skills)

    def test_receipt_reproducible_and_without_capture(self):
        result = self.run_check()
        self.assertEqual(result, self.run_check())
        self.assertEqual(result["status"], "isolated_codex_evidence")
        self.assertEqual(result["workflowCommit"], CHECKOUT)
        self.assertEqual(result["profiles"]["consulta"]["tools"], 1)
        self.assertNotIn("Synthetic stock", json.dumps(result))
        self.assertNotIn("annotations", json.dumps(result))

    def test_build_uses_pinned_evidence_and_never_embeds_it(self):
        sha256 = self.write_archive()
        first = build(self.archive, sha256, CHECKOUT, self.skills, 38765)
        self.assertEqual(first, build(self.archive, sha256, CHECKOUT, self.skills, 38765))
        with ZipFile(io.BytesIO(first)) as zip_file:
            self.assertEqual(len(zip_file.namelist()), 5)
            self.assertNotIn("consulta.tools-list.json", zip_file.namelist())
            server = json.loads(zip_file.read("plugins/vendai-catalog-lab/.mcp.json"))
            self.assertEqual(
                server["mcpServers"]["vendai_catalog_lab"]["url"],
                "http://127.0.0.1:38765/mcp",
            )
        with self.assertRaisesRegex(ValueError, "ZIP hash mismatch"):
            build(self.archive, "b" * 64, CHECKOUT, self.skills, 38765)

    def test_refuses_unpinned_or_mismatched_archive(self):
        with self.assertRaisesRegex(ValueError, "archive SHA"):
            self.run_check(pin="BAD")
        with self.assertRaisesRegex(ValueError, "ZIP hash mismatch"):
            self.run_check(pin="b" * 64)

    def test_refuses_wrong_checkout(self):
        with self.assertRaisesRegex(ValueError, "checkout"):
            self.run_check(checkout="b" * 40)

    def test_refuses_changed_capture_even_with_matching_outer_digest(self):
        self.files["total.tools-list.json"] += b" "
        with self.assertRaisesRegex(ValueError, "tools-list hash mismatch"):
            self.run_check()

    def test_refuses_extra_archive_entry(self):
        self.files["../private.json"] = b"{}"
        with self.assertRaisesRegex(ValueError, "Unexpected or duplicate"):
            self.run_check()

    def test_refuses_symlink_entry(self):
        with self.assertRaisesRegex(ValueError, "Unsafe archive entry"):
            self.run_check(symlink=True)

    def test_refuses_other_scope(self):
        file = "consulta.provenance.json"
        self.files[file] = self.files[file].replace(b"isolated_test_only", b"production")
        with self.assertRaisesRegex(ValueError, "scope"):
            self.run_check()

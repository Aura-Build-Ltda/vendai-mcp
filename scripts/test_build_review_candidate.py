"""Exercise the candidate packager without any live calls or real evidence."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build_preview import ROOT, SUPPORTED
from build_review_candidate import build
from verify_release_preflight import digest
from verify_served_catalog import HINTS, PROFILES


class ReviewCandidateBuildTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        work = Path(tmp.name)
        self.evidence = work / "evidence"
        self.evidence.mkdir()
        self.output = work / "one"
        self.second = work / "two"
        self.root = work / "repo"
        self.root.mkdir()
        # Copy only package inputs to isolate deliberate fixture modifications.
        for directory in ("catalog", "public"):
            shutil.copytree(ROOT / directory, self.root / directory)
        for source in (
            "LICENSE",
            "plugins/vendai/plugin.json",
            "plugins/vendai/.claude-plugin/plugin.json",
            "plugins/vendai/mcp.json",
            "plugins/vendai/assets/icon-maskable-512.png",
        ):
            destination = self.root / source
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / source, destination)
        for profile in PROFILES:
            self.write_evidence(profile, SUPPORTED)

    def write_evidence(self, profile, names):
        tools = [
            {
                "name": name,
                "description": "Fictional contract for offline tests",
                "inputSchema": {"type": "object", "additionalProperties": False},
                "outputSchema": {"type": "object", "additionalProperties": False},
            }
            for name in sorted(names)
        ]
        export = {
            "schemaVersion": 1,
            "status": "reviewed",
            "profile": profile,
            "tools": tools,
        }
        capture = {
            "jsonrpc": "2.0",
            "id": 17,
            "result": {"tools": [{**tool, "annotations": HINTS} for tool in tools]},
        }
        for suffix, data in (("export", export), ("tools-list", capture)):
            (self.evidence / f"{profile}.{suffix}.json").write_text(
                json.dumps(data), encoding="utf-8"
            )

    def test_repeats_byte_for_byte_and_keeps_evidence_out_of_zip(self):
        command = [sys.executable, str(ROOT / "scripts/build_review_candidate.py"),
                   "--evidence", str(self.evidence), "--output"]
        first = subprocess.run(
            [*command, str(self.output)], cwd=ROOT, check=True, capture_output=True, text=True
        )
        subprocess.run(
            [*command, str(self.second)], cwd=ROOT, check=True, capture_output=True, text=True
        )
        archive = Path(first.stdout.strip())
        self.assertEqual(archive.parent, self.output)
        self.assertTrue(archive.is_file())
        for path in self.output.iterdir():
            self.assertEqual(path.read_bytes(), (self.second / path.name).read_bytes())
        metadata = json.loads(archive.with_suffix(".json").read_bytes())
        self.assertEqual(metadata["status"], "unpublished_review_candidate")
        self.assertEqual(metadata["archive"]["sha256"], digest(archive.read_bytes()))
        self.assertEqual(
            metadata["profiles"]["consulta"]["captureSha256"],
            digest((self.evidence / "consulta.tools-list.json").read_bytes()),
        )
        with ZipFile(archive) as release:
            self.assertEqual(
                set(release.namelist()),
                {
                    "LICENSE", "plugin.json", "mcp.json", "assets/icon-maskable-512.png",
                    "skills/usar-o-vendai/SKILL.md",
                },
            )
            for path in release.namelist():
                self.assertNotIn(b"Fictional contract", release.read(path))
            self.assertEqual(
                release.read("mcp.json"), (self.root / "plugins/vendai/mcp.json").read_bytes()
            )
        self.assertIn("candidato local não publicado", (self.output / f"{archive.stem}-README.md").read_text())

    def test_rejects_reused_output_without_overwriting_existing_build(self):
        archive = build(self.root, self.evidence, self.output)
        previous = {p.name: p.read_bytes() for p in self.output.iterdir()}
        with self.assertRaisesRegex(ValueError, "Use a new output directory"):
            build(self.root, self.evidence, self.output)
        self.assertEqual({p.name: p.read_bytes() for p in self.output.iterdir()}, previous)
        self.assertTrue(archive.is_file())

    def test_no_output_when_any_profile_is_missing(self):
        (self.evidence / "total.tools-list.json").unlink()
        with self.assertRaisesRegex(ValueError, "Missing or unsafe evidence"):
            build(self.root, self.evidence, self.output)
        self.assertFalse(self.output.exists())

    def test_no_output_when_a_tool_is_not_served_in_every_profile(self):
        self.write_evidence("consulta", {"sales_summary"})
        with self.assertRaisesRegex(ValueError, "not served in the consulta profile"):
            build(self.root, self.evidence, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_links_in_additional_skills(self):
        relative = self.root / "public/skills/additional"
        relative.mkdir()
        (relative / "SKILL.md").write_text("Use sales_summary. https://internal.example/")
        with self.assertRaisesRegex(ValueError, "Links require release review"):
            build(self.root, self.evidence, self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()

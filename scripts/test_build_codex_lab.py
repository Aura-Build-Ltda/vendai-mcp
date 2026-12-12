import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from zipfile import ZipFile

from build_codex_lab import build
from verify_release_preflight import digest


class CodexLabTests(TestCase):
    def test_rejects_invalid_ports(self):
        for port in (0, 443, 65536, True, "38765"):
            with self.subTest(port=port), self.assertRaises(ValueError):
                build(Path("."), "0" * 64, "a" * 40, Path("."), port)

    def test_manifest_skills_and_archive_scope(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            doc = root / "estoque-consulta" / "SKILL.md"
            doc.parent.mkdir()
            doc.write_bytes(b"---\nname: estoque-consulta\n---\nConsult inventory.\n")
            check = {"skills": [{"name": "estoque-consulta", "sha256": digest(doc.read_bytes())}]}
            with mock.patch("build_codex_lab.verify_archive", return_value=check):
                data = build(root, "0" * 64, "a" * 40, root, 38765)
                self.assertEqual(data, build(root, "0" * 64, "a" * 40, root, 38765))
                with ZipFile(io.BytesIO(data)) as archive:
                    self.assertEqual(set(archive.namelist()), {
                        ".agents/plugins/marketplace.json", "README.md",
                        "plugins/vendai-catalog-lab/.mcp.json",
                        "plugins/vendai-catalog-lab/.codex-plugin/plugin.json",
                        "plugins/vendai-catalog-lab/skills/estoque-consulta/SKILL.md",
                    })
                    self.assertEqual(
                        json.loads(archive.read("plugins/vendai-catalog-lab/.mcp.json")),
                        {"mcpServers": {"vendai_catalog_lab": {"type": "http", "url": "http://127.0.0.1:38765/mcp"}}},
                    )
                    self.assertEqual(archive.read("plugins/vendai-catalog-lab/skills/estoque-consulta/SKILL.md"), doc.read_bytes())
                doc.write_bytes(b"Changed after review.")
                with self.assertRaisesRegex(ValueError, "skill changed"):
                    build(root, "0" * 64, "a" * 40, root, 38765)

    def test_rejects_nonportable_skill_paths(self):
        with mock.patch("build_codex_lab.verify_archive", return_value={"skills": [{"name": "../danger"}]}):
            with self.assertRaisesRegex(ValueError, "Invalid skill name"):
                build(Path("."), "0" * 64, "a" * 40, Path("."), 38765)

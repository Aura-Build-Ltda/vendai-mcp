import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from build_preview import ROOT, SOURCE, build, package_files


class PreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name in ("plugins", "public", "catalog"):
            shutil.copytree(ROOT / name, self.root / name)
        shutil.copy(ROOT / "LICENSE", self.root / "LICENSE")

    def change(self, name, transform):
        path = self.root / name
        data = json.loads(path.read_text(encoding="utf-8"))
        transform(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_reproducibility_and_contents(self):
        a = build(self.root, self.root / "one")
        b = build(self.root, self.root / "two")
        self.assertEqual(a.read_bytes(), b.read_bytes())
        with ZipFile(a) as archive:
            self.assertEqual(
                archive.namelist(),
                ["LICENSE", "assets/icon-maskable-512.png", "mcp.json", "plugin.json",
                 "skills/usar-o-vendai/SKILL.md"],
            )
            self.assertIsNone(archive.testzip())
        self.assertEqual(a.with_suffix(".sha256").read_text().split()[0],
                         hashlib.sha256(a.read_bytes()).hexdigest())

    def test_codex_compat_has_one_server_and_keeps_openai_auth(self):
        a = build(self.root, self.root / "one", layout="codex-compat")
        b = build(self.root, self.root / "two", layout="codex-compat")
        self.assertEqual(a.read_bytes(), b.read_bytes())
        portable = build(self.root, self.root / "one")
        with ZipFile(a) as compat, ZipFile(portable) as original:
            self.assertEqual(compat.namelist(), [
                ".codex-plugin/plugin.json", ".mcp.json", "LICENSE",
                "assets/icon-maskable-512.png", "skills/usar-o-vendai/SKILL.md",
            ])
            manifest = json.loads(compat.read(".codex-plugin/plugin.json"))
            source = json.loads(original.read("plugin.json"))
            self.assertEqual((manifest["name"], manifest["version"]),
                             (source["name"], source["version"]))
            self.assertEqual(manifest["mcpServers"], "./.mcp.json")
            self.assertEqual(manifest["skills"], "./skills/")
            old_server = json.loads(original.read("mcp.json"))["mcpServers"]["vendai"]
            self.assertEqual(json.loads(compat.read(".mcp.json")), {
                "mcpServers": {"vendai": {**old_server, "type": "http"}},
            })
            skill = "skills/usar-o-vendai/SKILL.md"
            self.assertEqual(compat.read(skill), original.read(skill))

    def test_codex_compat_rejects_endpoint_drift_before_projection(self):
        self.change(
            "plugins/vendai/mcp.json",
            lambda m: m["mcpServers"]["vendai"].update(url="https://example.test"),
        )
        with self.assertRaisesRegex(ValueError, "canonical"):
            build(self.root, self.root / "out", layout="codex-compat")

    def test_rejects_noncanonical_endpoint(self):
        self.change("plugins/vendai/mcp.json", lambda m: m["mcpServers"]["vendai"].update(url="https://example.test"))
        with self.assertRaisesRegex(ValueError, "canonical"):
            package_files(self.root)

    def test_rejects_tool_unavailable_in_production(self):
        self.change("catalog/consulta-preview.json", lambda d: d["tools"][0].update(name="cancel_order"))
        with self.assertRaisesRegex(ValueError, "outside"):
            package_files(self.root)

    def test_rejects_unreviewed_skill_reference(self):
        path = self.root / "public/skills/usar-o-vendai/SKILL.md"
        path.write_text(path.read_text(encoding="utf-8") + "\nUse a ação cancel_order.\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Onboarding"):
            package_files(self.root)

    def test_rejects_dcr_endpoint_drift(self):
        self.change(
            "plugins/vendai/mcp.json",
            lambda m: m["mcpServers"]["vendai"]["extensions"]["com.openai"]["auth"].update(
                registrationUrl="https://auth.vendai.me/oauth/register",
            ),
        )
        with self.assertRaisesRegex(ValueError, "canonical"):
            package_files(self.root)

    def test_rejects_extra_headers(self):
        self.change("plugins/vendai/mcp.json", lambda m: m["mcpServers"]["vendai"].update(
            headers={"Authorization": "fixture-private-header"},
        ))
        with self.assertRaisesRegex(ValueError, "canonical"):
            package_files(self.root)

    def test_validates_observed_discovery_without_requiring_network(self):
        metadata = {
            "issuer": "https://mcp.vendai.me",
            "authorization_endpoint": "https://auth.vendai.me/oauth/autorizar-candidato",
            "token_endpoint": "https://mcp.vendai.me/oauth/token",
            "registration_endpoint": "https://mcp.vendai.me/oauth/register",
            "code_challenge_methods_supported": ["S256"],
        }
        package_files(self.root, oauth_metadata=metadata)
        metadata["token_endpoint"] += "/other"
        with self.assertRaisesRegex(ValueError, "discovery"):
            package_files(self.root, oauth_metadata=metadata)

    def test_rejects_modified_source_even_with_same_tools(self):
        source = self.root / SOURCE
        source.write_bytes(source.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "digest"):
            package_files(self.root)

    def test_rejects_edited_contract_even_with_same_name(self):
        self.change("catalog/consulta-preview.json", lambda d: d["tools"][0]["outputSchema"].update(
            additionalProperties=True,
        ))
        with self.assertRaisesRegex(ValueError, "approved producer export"):
            package_files(self.root)


if __name__ == "__main__":
    unittest.main()

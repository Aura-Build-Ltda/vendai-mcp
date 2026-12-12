"""Build a localhost-only, installable Codex laboratory plugin from reviewed skills."""
import argparse
import io
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, BadZipFile, ZipFile, ZipInfo

from build_preview import json_bytes
from verify_catalog_archive import verify_archive
from verify_release_preflight import digest, require

PLUGIN = "vendai-catalog-lab"
SERVER = "vendai_catalog_lab"
VERSION = "0.0.1"
MARKET = "vendai-catalog-laboratorio"


def build(
    evidence: Path, archive_sha: str, checkout: str, skills: Path, port: int
) -> bytes:
    require(type(port) is int and 1024 <= port <= 65535, "The port must be unprivileged.")
    inventory = verify_archive(evidence, archive_sha, checkout, skills)
    prefix = f"plugins/{PLUGIN}"
    config = {
        "mcpServers": {SERVER: {"type": "http", "url": f"http://127.0.0.1:{port}/mcp"}}
    }
    manifest = {
        "name": PLUGIN,
        "version": VERSION,
        "description": "Teste isolado Vend.AI: catálogo de consulta e dados fictícios.",
        "skills": "./skills/",
        "mcpServers": "./.mcp.json",
    }
    files = {
        ".agents/plugins/marketplace.json": json_bytes(
            {"name": MARKET, "plugins": [{"name": PLUGIN, "source": {"source": "local", "path": f"./{prefix}"}}]}
        ),
        f"{prefix}/.codex-plugin/plugin.json": json_bytes(manifest),
        f"{prefix}/.mcp.json": json_bytes(config),
        "README.md": (
            b"# Vend.AI MCP laboratory\n\n"
            b"Internal Codex installation test. Loopback only, synthetic data, no OAuth or production.\n"
            b"Install in an isolated Codex home, never in a user workspace. Requires the matching local fixture.\n"
        ),
    }
    for entry in inventory["skills"]:
        name = entry["name"]
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name) is not None, "Invalid skill name")
        document = skills / name / "SKILL.md"
        require(document.is_file() and not document.is_symlink(), f"{name}: unsafe skill document")
        raw = document.read_bytes()
        require(digest(raw) == entry["sha256"], f"{name}: skill changed after preflight")
        files[f"{prefix}/skills/{name}/SKILL.md"] = raw
    sink = io.BytesIO()
    with ZipFile(sink, "w") as archive:
        for path, data in sorted(files.items()):
            item = ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    return sink.getvalue()


def main() -> None:
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--evidence", type=Path, required=True, help="Pinned CI evidence ZIP")
    cli.add_argument("--sha256", required=True)
    cli.add_argument("--checkout", required=True)
    cli.add_argument("--skills", type=Path, required=True)
    cli.add_argument("--port", type=int, required=True)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    try:
        require(args.output.name.endswith(".lab.zip"), "Use a .lab.zip output")
        result = build(args.evidence, args.sha256, args.checkout, args.skills, args.port)
        with args.output.open("xb") as output:
            output.write(result)
    except (OSError, ValueError, BadZipFile, RuntimeError) as exc:
        cli.exit(1, f"Laboratory build failed: {exc}\n")
    print(digest(result))


if __name__ == "__main__":
    main()

"""Build a deterministic, unpublished preview of the portable Vend.AI package."""

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "catalog/source/consulta-production-candidate.json"
CANONICAL = "https://mcp.vendai.me"
OAUTH_ENDPOINTS = {
    "authorizationUrl": ("authorization_endpoint", "https://auth.vendai.me/oauth/autorizar-candidato"),
    "tokenUrl": ("token_endpoint", CANONICAL + "/oauth/token"),
    "registrationUrl": ("registration_endpoint", CANONICAL + "/oauth/register"),
}
SUPPORTED = {"inventory_value", "sales_summary"}
ONBOARDING = "skills/usar-o-vendai/SKILL.md"
FORBIDDEN = re.compile(
    r"homolog[.]|://(?:localhost|127[.]0[.]0[.]1)|app[.]vendai[.]me/mcp|"
    r"BEGIN [A-Z ]*PRIVATE KEY|\b(?:ghp_|gho_|github_pat_)[a-zA-Z0-9_]{20,}",
    re.IGNORECASE,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def require_mcp_manifest(data, metadata=None):
    expected = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
        "mcpServers": {
            "vendai": {
                "type": "streamable-http",
                "url": CANONICAL,
                "extensions": {
                    "com.openai": {
                        "auth": {
                            "type": "oauth",
                            "client": {"mode": "dcr"},
                            **{key: url for key, (_, url) in OAUTH_ENDPOINTS.items()},
                        },
                    },
                },
            },
        },
    }
    require(data == expected, "Expected only the canonical Streamable HTTP + OAuth DCR connection")
    if metadata is not None:
        require(
            metadata.get("issuer") == CANONICAL
            and "S256" in metadata.get("code_challenge_methods_supported", [])
            and all(metadata.get(field) == url for field, url in OAUTH_ENDPOINTS.values()),
            "OAuth discovery does not match the manifest",
        )


def package_files(root=ROOT, *, oauth_metadata=None):
    base = root / "plugins" / "vendai"
    data = read_json(root / "catalog" / "consulta-preview.json")
    require(set(data) == {"source", "profile", "status", "tools"}, "Invalid preview catalog fields")
    require(data["profile"] == "consulta" and data["status"] == "unpublished_preview", "Not a preview")
    source = data["source"]
    require(
        isinstance(source.get("commit"), str) and re.fullmatch(r"[0-9a-f]{40}", source["commit"])
        and isinstance(source.get("sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", source["sha256"])
        and source == {
            "repository": "Aura-Build-Ltda/vend-ai",
            "commit": source.get("commit"),
            "path": "docs/mcp/public-candidate-catalog.json",
            "sha256": source.get("sha256"),
        },
        "Invalid schema provenance",
    )
    tools = data["tools"]
    require(
        isinstance(tools, list)
        and len(tools) == len(SUPPORTED)
        and {tool["name"] for tool in tools} == SUPPORTED,
        "Preview may not declare tools outside the current production acceptance",
    )
    for tool in tools:
        require(
            set(tool) == {"name", "description", "inputSchema", "outputSchema"}
            and tool["inputSchema"].get("type") == "object"
            and tool["outputSchema"].get("type") == "object",
            "Only portable tool contracts may enter the preview",
        )

    raw_source = (root / SOURCE).read_bytes()
    require(hashlib.sha256(raw_source).hexdigest() == source["sha256"], "Pinned source digest differs")
    original = json.loads(raw_source)
    require(
        set(original) == {"schemaVersion", "status", "tools"}
        and original["schemaVersion"] == 1
        and original["status"] == "unpublished_candidate"
        and sorted(original["tools"], key=lambda tool: tool["name"])
        == sorted(tools, key=lambda tool: tool["name"]),
        "Preview contracts differ from the approved producer export",
    )

    manifest = read_json(base / "plugin.json")
    require(re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"]), "A semantic version is required")
    compatibility = read_json(base / ".claude-plugin" / "plugin.json")
    require(compatibility["version"] == manifest["version"], "Manifest versions differ")
    plugin = manifest["extensions"]["com.openai"]
    require(plugin["onboardingSkill"] == "./" + ONBOARDING, "Unexpected onboarding skill")
    positives = plugin["review"]["test_cases"]["positive"]
    negatives = plugin["review"]["test_cases"]["negative"]
    require(len(positives) == 5 and len(negatives) == 3, "Expected five positive and three negative cases")
    require(
        all(case.get("tools_triggered") in SUPPORTED for case in positives)
        and {c["tools_triggered"] for c in positives} == SUPPORTED,
        "Review cases do not match the accepted tools",
    )

    require_mcp_manifest(read_json(base / "mcp.json"), oauth_metadata)

    skill = root / "public" / ONBOARDING
    skill_text = skill.read_text(encoding="utf-8")
    tool_refs = set(re.findall(r"\b[a-z]+(?:_[a-z0-9]+)+\b", skill_text))
    require(tool_refs == SUPPORTED, f"Onboarding tool references differ: {sorted(tool_refs)}")
    files = {
        "LICENSE": root / "LICENSE",
        "plugin.json": base / "plugin.json",
        "mcp.json": base / "mcp.json",
        ONBOARDING: skill,
    }
    for field in ("logo", "logoDark", "composerIcon", "composerIconDark"):
        asset = plugin["interface"][field].removeprefix("./")
        require(re.fullmatch(r"assets/[a-z0-9-]+\.png", asset), f"Unsafe icon path: {field}")
        files[asset] = base / PurePosixPath(asset)
    for target, path in files.items():
        require(
            path.is_file() and not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),
            f"Missing or unsafe package file: {target}",
        )
        if target.endswith((".json", ".md")):
            require(not FORBIDDEN.search(path.read_text(encoding="utf-8")), f"Disallowed content: {target}")
    require(not FORBIDDEN.search(json.dumps(data, ensure_ascii=False)), "Disallowed catalog content")
    return manifest["version"], files


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


def codex_compat_files(files):
    """Project the verified preview into the Codex compatibility layout."""
    portable = json.loads(files["plugin.json"].read_bytes())
    entry = json.loads(files["mcp.json"].read_bytes())["mcpServers"]["vendai"]
    openai = portable["extensions"]["com.openai"]
    # Keep the submission metadata. The portable MCP parser rejects the server's
    # extensions field; Codex's compatibility parser accepts this placement.
    compat_mcp = {"mcpServers": {"vendai": {**entry, "type": "http"}}}
    compat_plugin = {
        **{
            key: portable[key]
            for key in (
                "name", "version", "description", "author", "homepage",
                "repository", "license", "keywords",
            )
        },
        "interface": openai["interface"],
        "skills": "./skills/",
        "mcpServers": "./.mcp.json",
    }
    generated = {
        ".codex-plugin/plugin.json": json_bytes(compat_plugin),
        ".mcp.json": json_bytes(compat_mcp),
    }
    for path, content in generated.items():
        require(not FORBIDDEN.search(content.decode()), f"Disallowed content: {path}")
    return generated


def write_archive(archive, payload):
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as z:
        for target, content in sorted(payload.items()):
            info = ZipInfo(target, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)

def build(root, output, *, oauth_metadata=None, layout="portable"):
    version, files = package_files(root, oauth_metadata=oauth_metadata)
    require(layout in {"portable", "codex-compat"}, "Unknown preview layout")
    if layout == "codex-compat":
        payload = codex_compat_files(files)
        payload.update(
            (path, source.read_bytes())
            for path, source in files.items()
            if path not in {"plugin.json", "mcp.json"}
        )
    else:
        payload = {path: source.read_bytes() for path, source in files.items()}
    suffix = "-codex-compat" if layout == "codex-compat" else ""
    output.mkdir(parents=True, exist_ok=True)
    archive = output / f"vendai-{version}{suffix}-preview.zip"
    write_archive(archive, payload)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".sha256").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return archive


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True)
    cli.add_argument("--oauth-metadata", type=Path, help="Optional saved public issuer discovery JSON")
    cli.add_argument(
        "--layout", choices=("portable", "codex-compat"), default="portable",
        help="Unpublished packaging layout to verify; default is unchanged",
    )
    args = cli.parse_args()
    metadata = read_json(args.oauth_metadata) if args.oauth_metadata else None
    print(build(ROOT, args.output, oauth_metadata=metadata, layout=args.layout))

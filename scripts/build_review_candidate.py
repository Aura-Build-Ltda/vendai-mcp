"""Build a local review candidate; never submit, publish, or change the served MCP."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from build_preview import ROOT, json_bytes, package_files, require, write_archive
from verify_release_preflight import digest, preflight


def build(root, evidence, output):
    require(not output.exists() and not output.is_symlink(), "Use a new output directory")
    # Keep the current, separately verified manifests, icons and license untouched.
    # The reviewed-candidate path does not widen what the manifest claims.
    version, static_files = package_files(root)
    skills_dir = root / "public" / "skills"
    result = preflight(evidence, skills_dir)
    payload = {
        target: source.read_bytes()
        for target, source in static_files.items()
        if not target.startswith("skills/")
    }
    for skill in result["skills"]:
        relative = f"skills/{skill['name']}/SKILL.md"
        source = root / "public" / relative
        require(
            source.resolve().is_relative_to(root.resolve()),
            f"Unsafe public skill path: {relative}",
        )
        content = source.read_bytes()
        require(digest(content) == skill["sha256"], f"Skill changed after verification: {relative}")
        require(
            b"://" not in content.lower() and b"www." not in content.lower(),
            f"Links require release review: {relative}",
        )
        payload[relative] = content

    output.parent.mkdir(parents=True, exist_ok=True)
    prefix = f"vendai-{version}-unpublished-candidate"
    with TemporaryDirectory(dir=output.parent) as stage:
        tmp = Path(stage) / "candidate"
        tmp.mkdir()
        archive = tmp / f"{prefix}.zip"
        write_archive(archive, payload)
        sha256 = digest(archive.read_bytes())
        result.update(
            status="unpublished_review_candidate",
            version=version,
            archive={"name": archive.name, "sha256": sha256},
            archiveFiles=sorted(payload),
        )
        (tmp / f"{prefix}.json").write_bytes(json_bytes(result))
        (tmp / f"{prefix}.sha256").write_text(
            f"{sha256}  {archive.name}\n", encoding="utf-8"
        )
        lines = [
            f"# Vend.AI {version}: candidato local não publicado",
            "",
            "O gate compara os contratos fornecidos; não comprova origem, instalação,",
            "OAuth em cliente externo, catálogo ativo ou aprovação para publicação.",
            "",
            "## Perfis na evidência verificada",
            "",
            *[f"- {p}: {row['tools']} ferramenta(s)." for p, row in sorted(result["profiles"].items())],
            "",
            "## Skills de public/skills incluídas no ZIP",
            "",
            *[f"- {skill['name']}: {', '.join(skill['tools'])}." for skill in result["skills"]],
            "",
            f"Arquivo: {archive.name}",
            f"SHA-256: {sha256}",
        ]
        (tmp / f"{prefix}-README.md").write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )
        require(not output.exists() and not output.is_symlink(), "Use a new output directory")
        tmp.rename(output)
    return output / f"{prefix}.zip"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--evidence", required=True, type=Path)
    cli.add_argument("--output", required=True, type=Path)
    args = cli.parse_args()
    try:
        print(build(ROOT, args.evidence, args.output))
    except (OSError, UnicodeError, json.JSONDecodeError):
        cli.exit(1, "Could not read the package files or evidence.\n")
    except ValueError as exc:
        cli.exit(1, f"Review candidate rejected: {exc}\n")


if __name__ == "__main__":
    main()

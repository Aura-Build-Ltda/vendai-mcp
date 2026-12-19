"""Check evidence and build the offline inventory for a single public package."""

import argparse
import hashlib
import json
import re
from pathlib import Path

from build_preview import FORBIDDEN
from verify_served_catalog import PROFILES, require, verify

SKILL_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")
TOOL_REF = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def read_evidence(directory, name):
    path = directory / name
    require(
        path.is_file() and not path.is_symlink(), f"Missing or unsafe evidence: {name}"
    )
    raw = path.read_bytes()
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    return raw, data


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def preflight(evidence, skills_dir):
    require(
        evidence.is_dir() and not evidence.is_symlink(), "Invalid evidence directory"
    )
    require(
        skills_dir.is_dir() and not skills_dir.is_symlink(),
        "Invalid staged skills directory",
    )
    inventory = {}
    offered = {}
    for profile in PROFILES:
        raw, export = read_evidence(evidence, f"{profile}.export.json")
        capture_raw, capture = read_evidence(evidence, f"{profile}.tools-list.json")
        try:
            count = verify(export, capture, profile)
        except ValueError as exc:
            raise ValueError(f"{profile}: {exc}") from None
        require(
            not FORBIDDEN.search(raw.decode("utf-8")),
            f"{profile}: disallowed export content",
        )
        inventory[profile] = {
            "exportSha256": digest(raw),
            "captureSha256": digest(capture_raw),
            "tools": count,
        }
        offered[profile] = {tool["name"] for tool in export["tools"]}

    skills = []
    for folder in sorted(skills_dir.iterdir()):
        require(
            folder.is_dir()
            and not folder.is_symlink()
            and SKILL_NAME.fullmatch(folder.name),
            "Unexpected entry in the staged skills directory",
        )
        doc = folder / "SKILL.md"
        require(
            set(folder.iterdir()) == {doc} and doc.is_file() and not doc.is_symlink(),
            f"{folder.name}: stage only the SKILL.md file",
        )
        raw = doc.read_bytes()
        content = raw.decode("utf-8")
        require(
            not FORBIDDEN.search(content), f"{folder.name}: disallowed skill content"
        )
        refs = sorted(set(TOOL_REF.findall(content)))
        require(refs, f"{folder.name}: no MCP tool references")
        for profile, tools in offered.items():
            require(
                set(refs) <= tools,
                f"{folder.name}: tool reference not served in the {profile} profile",
            )
        skills.append({"name": folder.name, "sha256": digest(raw), "tools": refs})
    require(skills, "Stage at least one public skill")

    return {
        "schemaVersion": 1,
        "status": "offline_preflight",
        "profiles": inventory,
        "skills": skills,
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--evidence", type=Path, required=True)
    cli.add_argument("--skills", type=Path, required=True)
    args = cli.parse_args()
    try:
        result = preflight(args.evidence, args.skills)
    except (OSError, UnicodeError, json.JSONDecodeError):
        cli.exit(1, "Could not read staged skills or JSON evidence.\n")
    except ValueError as exc:
        cli.exit(1, f"Release preflight failed: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

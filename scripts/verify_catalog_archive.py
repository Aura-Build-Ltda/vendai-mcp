"""Verify a pinned, isolated Codex evidence ZIP without publishing its contents."""

import argparse
import io
import json
import re
import stat
import tempfile
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from verify_release_preflight import PROFILES, digest, preflight, read_evidence, require

SUFFIXES = ("export", "tools-list", "provenance")
NAMES = {f"{profile}.{suffix}.json" for profile in PROFILES for suffix in SUFFIXES}
FIELDS = {
    "codexVersion",
    "exportSha256",
    "mcpProtocol",
    "profile",
    "scope",
    "toolsListSha256",
    "workflowCommit",
}
LIMIT = 8 * 1024 * 1024


def verify_archive(archive_path, archive_sha, checkout, skills):
    require(re.fullmatch(r"[0-9a-f]{64}", archive_sha), "Require a pinned archive SHA-256")
    require(re.fullmatch(r"[0-9a-f]{40}", checkout), "Require a full checkout SHA")
    require(
        archive_path.is_file()
        and not archive_path.is_symlink()
        and archive_path.stat().st_size <= LIMIT,
        "Missing, oversized, or unsafe evidence ZIP",
    )
    with archive_path.open("rb") as source:
        data = source.read(LIMIT + 1)
    require(len(data) <= LIMIT and digest(data) == archive_sha, "Evidence ZIP hash mismatch")
    with ZipFile(io.BytesIO(data)) as archive, tempfile.TemporaryDirectory() as temporary:
        entries = archive.infolist()
        require(
            len(entries) == len(NAMES) and {f.filename for f in entries} == NAMES,
            "Unexpected or duplicate evidence entries",
        )
        require(sum(f.file_size for f in entries) <= LIMIT, "Expanded evidence exceeds size limit")
        root = Path(temporary)
        for entry in entries:
            kind = stat.S_IFMT(entry.external_attr >> 16)
            require(kind in (0, stat.S_IFREG) and not entry.flag_bits & 1, "Unsafe archive entry")
            (root / entry.filename).write_bytes(archive.read(entry))
        clients = set()
        for profile in PROFILES:
            _, provenance = read_evidence(root, f"{profile}.provenance.json")
            require(type(provenance) is dict and set(provenance) == FIELDS, "Invalid provenance fields")
            require(
                provenance["scope"] == "isolated_test_only"
                and provenance["workflowCommit"] == checkout
                and provenance["profile"] == profile,
                f"{profile}: provenance scope, checkout, or profile mismatch",
            )
            for suffix, field in (("export", "exportSha256"), ("tools-list", "toolsListSha256")):
                require(
                    digest((root / f"{profile}.{suffix}.json").read_bytes()) == provenance[field],
                    f"{profile}: {suffix} hash mismatch",
                )
            version, protocol = provenance["codexVersion"], provenance["mcpProtocol"]
            require(
                isinstance(version, str)
                and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9.]+)?", version)
                and protocol in ("2025-06-18", "2025-11-25", "2026-07-28"),
                "Invalid client or protocol version",
            )
            clients.add(version)
        require(len(clients) == 1, "Mixed Codex versions are not a single test run")
        inventory = preflight(root, skills)
    return {
        **inventory,
        "status": "isolated_codex_evidence",
        "archiveSha256": archive_sha,
        "workflowCommit": checkout,
        "codexVersion": clients.pop(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--checkout", required=True)
    parser.add_argument("--skills", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = verify_archive(args.archive, args.sha256, args.checkout, args.skills)
    except (OSError, ValueError, BadZipFile, RuntimeError) as exc:
        parser.exit(1, f"Catalog evidence rejected: {exc}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

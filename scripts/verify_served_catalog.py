"""Compare a reviewed Vend.AI export with an authenticated tools/list capture (offline)."""

import argparse
import json
import re
from pathlib import Path

PROFILES = ("consulta", "operacao", "total")
CONTRACT = {"name", "description", "inputSchema", "outputSchema"}
MODERN_FIELDS = {"tools", "cacheScope", "resultType", "ttlMs", "_meta"}
SERVER_INFO_KEY = "io.modelcontextprotocol/serverInfo"
HINTS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def contracts(tools, *, observed):
    require(isinstance(tools, list) and tools, "Expected a nonempty list of tools")
    found = {}
    fields = CONTRACT | {"annotations"} if observed else CONTRACT
    for tool in tools:
        require(
            isinstance(tool, dict) and set(tool) == fields, "Unexpected tool fields"
        )
        name = tool["name"]
        require(
            isinstance(name, str)
            and re.fullmatch(r"[a-z][a-z0-9_]*", name) is not None,
            "Invalid tool identifier",
        )
        require(name not in found, "Duplicate tool identifier")
        require(
            isinstance(tool["description"], str) and tool["description"],
            "Missing description",
        )
        for key in ("inputSchema", "outputSchema"):
            spec = tool[key]
            require(
                isinstance(spec, dict) and spec.get("type") == "object",
                "Invalid tool schema",
            )
        require(
            tool["inputSchema"].get("additionalProperties") is False,
            "Open input schema",
        )
        if observed:
            hints = tool["annotations"]
            require(
                isinstance(hints, dict)
                and set(hints) == set(HINTS)
                and all(hints[key] is flag for key, flag in HINTS.items()),
                "Unexpected effect annotations",
            )
        found[name] = {field: tool[field] for field in CONTRACT}
    return found


def validate_list_result(result):
    require(isinstance(result, dict), "Capture must be a complete tool list")
    if set(result) == {"tools"}:
        return
    # SDK 2 Streamable HTTP adds a cache envelope after server/discover.
    # Require the exact no-cache, single-response form used by this evidence.
    require(set(result) == MODERN_FIELDS, "Capture must be complete with known fields")
    require(
        result["resultType"] == "complete"
        and result["cacheScope"] == "private"
        and type(result["ttlMs"]) is int
        and result["ttlMs"] == 0,
        "Expected a complete private result without caching",
    )
    meta = result["_meta"]
    require(
        isinstance(meta, dict) and set(meta) == {SERVER_INFO_KEY},
        "Unexpected catalog metadata",
    )
    server = meta[SERVER_INFO_KEY]
    require(
        isinstance(server, dict)
        and set(server) == {"name", "version"}
        and all(isinstance(value, str) and value for value in server.values()),
        "Expected only server name and version metadata",
    )


def verify(export, response, profile):
    require(
        isinstance(export, dict)
        and set(export) == {"schemaVersion", "status", "profile", "tools"}
        and type(export["schemaVersion"]) is int
        and export["schemaVersion"] == 1
        and export["status"] == "reviewed"
        and profile in PROFILES
        and export["profile"] == profile,
        "Expected a reviewed export for the selected profile",
    )
    require(
        isinstance(response, dict)
        and set(response) == {"jsonrpc", "id", "result"}
        and response["jsonrpc"] == "2.0"
        and type(response["id"]) in (str, int),
        "Expected only a tools/list success response body",
    )
    result = response["result"]
    validate_list_result(result)
    expected = contracts(export["tools"], observed=False)
    actual = contracts(result["tools"], observed=True)
    require(
        set(expected) == set(actual), "Served tool set differs from reviewed export"
    )
    # JSON comparison is type-sensitive (Python considers True == 1).
    require(
        canonical_json(expected) == canonical_json(actual),
        "Served tool contract differs from reviewed export",
    )
    return len(expected)


def canonical_json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--profile", choices=PROFILES, required=True)
    cli.add_argument("--export", type=Path, required=True)
    cli.add_argument("--response", type=Path, required=True)
    args = cli.parse_args()
    try:
        export = json.loads(args.export.read_text(encoding="utf-8"))
        response = json.loads(args.response.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        cli.exit(
            1,
            "Could not read a valid JSON input. Supply response bodies, not HTTP logs.\n",
        )
    try:
        count = verify(export, response, args.profile)
    except ValueError as exc:
        cli.exit(1, f"Catalog check failed: {exc}\n")
    print(
        f"Catalog matches: {args.profile}, {count} read-only tools. Offline comparison only."
    )


if __name__ == "__main__":
    main()

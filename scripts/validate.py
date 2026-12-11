#!/usr/bin/env python3
"""Validate manifest.json, every listed CIDR file, community uniqueness, and exclusion rules."""

import ipaddress
import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = REPO_ROOT / "manifest.json"

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,31}$")
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
COMMUNITY_RE = re.compile(r"^([0-9]{1,5}):([0-9]{1,5})$")
ALLOWED_TYPES = {"country", "cdn", "cloud", "service"}
ALLOWED_SOURCE_KINDS = {
    "he-country",
    "he-asn",
    "aws-ip-ranges",
    "openai-json",
    "google-services-json",
    "google-cloud-json",
    "static",
}
RESERVED_COMMUNITY_VALUES = {100, 200, *range(500, 600)}


def fail(errors: list[str], msg: str) -> None:
    errors.append(msg)


def validate_rel_path(rel: str, required_prefix: str, errors: list[str], label: str) -> Path | None:
    if not isinstance(rel, str) or not rel:
        fail(errors, f"{label}: path must be a non-empty string")
        return None
    if rel.startswith("/") or "://" in rel or "\\" in rel:
        fail(errors, f"{label}: path '{rel}' must be a relative POSIX path")
        return None
    parts = Path(rel).parts
    if any(p in ("..", ".") for p in parts) or not rel.startswith(required_prefix):
        fail(errors, f"{label}: path '{rel}' must stay inside '{required_prefix}'")
        return None
    full = (REPO_ROOT / rel).resolve()
    if not full.is_relative_to(REPO_ROOT.resolve()):
        fail(errors, f"{label}: path '{rel}' escapes repository root")
        return None
    if not full.is_file():
        fail(errors, f"{label}: file '{rel}' does not exist")
        return None
    return full


def load_cidrs(path: Path, errors: list[str], label: str, allow_empty: bool = False) -> list[ipaddress._BaseNetwork]:
    nets = []
    seen = set()
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        try:
            net = ipaddress.ip_network(line, strict=True)
        except ValueError as ex:
            fail(errors, f"{label}:{lineno}: invalid canonical CIDR '{line}' ({ex})")
            continue
        if net.prefixlen == 0:
            fail(errors, f"{label}:{lineno}: default route '{line}' is forbidden")
            continue
        if net in seen:
            fail(errors, f"{label}:{lineno}: duplicate CIDR '{line}'")
            continue
        seen.add(net)
        nets.append(net)
    if not allow_empty and not nets:
        fail(errors, f"{label}: file contains zero prefixes")
    return nets


def main() -> int:
    errors: list[str] = []

    if not MANIFEST_PATH.is_file():
        print("ERROR: manifest.json not found", file=sys.stderr)
        return 1

    try:
        manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError as ex:
        print(f"ERROR: invalid manifest.json: {ex}", file=sys.stderr)
        return 1

    if manifest.get("schemaVersion") != 1:
        fail(errors, f"manifest.schemaVersion must be 1 (got {manifest.get('schemaVersion')!r})")

    entries = manifest.get("lists")
    if not isinstance(entries, list) or not entries:
        fail(errors, "manifest.lists must be a non-empty array")
        entries = []

    seen_ids: set[str] = set()
    seen_paths: set[str] = set()
    seen_communities: set[int] = set()

    for idx, item in enumerate(entries):
        label = f"lists[{idx}]"
        if not isinstance(item, dict):
            fail(errors, f"{label}: entry must be an object")
            continue

        list_id = item.get("id")
        if not isinstance(list_id, str) or not ID_RE.match(list_id):
            fail(errors, f"{label}: invalid id {list_id!r}")
        else:
            label = f"lists[{idx}] ({list_id})"
            if list_id in seen_ids:
                fail(errors, f"{label}: duplicate id '{list_id}'")
            seen_ids.add(list_id)

        for field in ("name", "description"):
            val = item.get(field)
            if not isinstance(val, str) or not val.strip():
                fail(errors, f"{label}: '{field}' must be a non-empty string")

        list_type = item.get("type")
        if list_type not in ALLOWED_TYPES:
            fail(errors, f"{label}: type must be one of {sorted(ALLOWED_TYPES)} (got {list_type!r})")

        if list_type == "country":
            cc = item.get("country")
            if not isinstance(cc, str) or not COUNTRY_RE.match(cc):
                fail(errors, f"{label}: country list requires 2-letter uppercase 'country' code")

        comm_val = item.get("communityValue")
        if not isinstance(comm_val, int) or isinstance(comm_val, bool) or not (1 <= comm_val <= 65535):
            fail(errors, f"{label}: communityValue must be an integer in 1..65535 (got {comm_val!r})")
        else:
            if comm_val in RESERVED_COMMUNITY_VALUES:
                fail(errors, f"{label}: communityValue {comm_val} collides with BGPLite reserved range")
            if comm_val in seen_communities:
                fail(errors, f"{label}: duplicate communityValue {comm_val}")
            seen_communities.add(comm_val)

        deprecated = item.get("deprecatedCommunities", [])
        if not isinstance(deprecated, list):
            fail(errors, f"{label}: deprecatedCommunities must be an array")
        else:
            for c in deprecated:
                if not isinstance(c, str) or not (m := COMMUNITY_RE.match(c)):
                    fail(errors, f"{label}: invalid deprecated community {c!r}")
                else:
                    asn, val = int(m.group(1)), int(m.group(2))
                    if asn > 65535 or val > 65535:
                        fail(errors, f"{label}: deprecated community out of 16-bit range {c!r}")

        src = item.get("source")
        if src is not None:
            if not isinstance(src, dict) or src.get("kind") not in ALLOWED_SOURCE_KINDS:
                fail(errors, f"{label}: invalid source {src!r}")

        rel_path = item.get("path")
        if isinstance(rel_path, str):
            if rel_path in seen_paths:
                fail(errors, f"{label}: duplicate path '{rel_path}'")
            seen_paths.add(rel_path)
        list_file = validate_rel_path(rel_path, "lists/", errors, label)
        nets = load_cidrs(list_file, errors, rel_path) if list_file else []

        exclude_rel = item.get("excludePath")
        if exclude_rel is not None:
            ex_file = validate_rel_path(exclude_rel, "rules/", errors, f"{label} excludePath")
            if ex_file:
                excludes = load_cidrs(ex_file, errors, exclude_rel, allow_empty=True)
                for ex in excludes:
                    for net in nets:
                        if net.version == ex.version and net.overlaps(ex):
                            fail(errors, f"{label}: '{rel_path}' contains {net} overlapping excluded {ex} ({exclude_rel})")

    if errors:
        print(f"Validation FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(f"Validation PASSED: {len(entries)} lists verified cleanly.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

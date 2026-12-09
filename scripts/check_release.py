"""
Release consistency checks for Mawj (مَوْج).

    python scripts/check_release.py              # verify metadata is consistent
    python scripts/check_release.py --tag v1.3.0 # also verify a git tag matches
    python scripts/check_release.py --notes 1.3.0  # print release notes from CHANGELOG.md

Used by CI and the release workflow so a release can never ship with a
mismatched version, a missing changelog entry, or a hardcoded old version.
"""

import argparse
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import mawj  # noqa: E402

SEMVER = re.compile(r"^\d+\.\d+\.\d+(?:-[0-9A-Za-z.]+)?$")


def _read(rel: str) -> str:
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def changelog_section(version: str) -> str:
    text = _read("CHANGELOG.md")
    match = re.search(rf"^## \[{re.escape(version)}\][^\n]*\n(.*?)(?=^## \[|\Z)", text, re.M | re.S)
    return match.group(1).strip() if match else ""


def check(tag: str = None) -> list:
    errors = []
    v = mawj.__version__
    if not SEMVER.match(v):
        errors.append(f"mawj.__version__ '{v}' is not semantic (X.Y.Z).")

    from mawj.config import APP_VERSION
    if APP_VERSION != v:
        errors.append("mawj/config.py APP_VERSION does not come from mawj.__version__.")

    cff = re.search(r'^version:\s*"?([^"\n]+)"?', _read("CITATION.cff"), re.M)
    if not cff or cff.group(1).strip() != v:
        errors.append(f"CITATION.cff version must be {v}.")

    if not changelog_section(v):
        errors.append(f"CHANGELOG.md has no '## [{v}]' section.")

    for rel in ("installer/setup_wizard.py", "installer/install_core.py", "installer/Mawj_Setup.iss"):
        if re.search(r'["\']\d+\.\d+\.\d+["\']', _read(rel)):
            errors.append(f"{rel} contains a hardcoded version string; read it from mawj.__version__.")

    if tag is not None and tag.strip() != f"v{v}":
        errors.append(f"Tag '{tag}' does not match version v{v} in mawj/__init__.py.")
    return errors


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag")
    parser.add_argument("--notes")
    args = parser.parse_args()

    if args.notes:
        body = changelog_section(args.notes) or "See CHANGELOG.md."
        print(f"{body}\n\n---\n"
              f"**Install:** download `Mawj_Setup_v{args.notes}.exe` and run it "
              f"(existing installs update in place, and the in-app updater installs it automatically).\n\n"
              f"**Verify:** every file is listed with its SHA-256 in `SHA256SUMS.txt`, and build provenance "
              f"can be checked with `gh attestation verify <file> --repo {mawj.__github_owner__}/{mawj.__github_repo__}`.\n\n"
              f"Created by Eslam Ali and Mawj Contributors · MIT License")
        return 0

    errors = check(args.tag)
    for e in errors:
        print(f"ERROR: {e}", file=sys.stderr)
    if not errors:
        print(f"Release metadata OK for v{mawj.__version__}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

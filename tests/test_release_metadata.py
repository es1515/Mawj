"""Guards against shipping a release with inconsistent version, license or authorship metadata."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_release  # noqa: E402
import mawj  # noqa: E402


def test_release_metadata_is_consistent():
    assert check_release.check() == []


def test_wrong_tag_is_rejected():
    assert any("does not match" in e for e in check_release.check(tag="v0.0.1"))


def test_license_names_creator_and_contributors():
    with open(os.path.join(ROOT, "LICENSE"), encoding="utf-8") as f:
        text = f.read()
    assert "Copyright (c) 2026 Eslam Ali" in text and "Mawj Contributors" in text
    assert mawj.__copyright__ == "Copyright (c) 2026 Eslam Ali and Mawj Contributors"


def test_changelog_has_release_notes():
    notes = check_release.changelog_section(mawj.__version__)
    assert "- " in notes
    assert any(h in notes for h in ("### Added", "### Changed", "### Fixed"))

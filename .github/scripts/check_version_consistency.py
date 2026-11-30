#!/usr/bin/env python3
"""Check that the pipeline version is identical everywhere it is recorded.

Replacement for the `version_consistency` test of `nf-core pipelines lint`, which
requires purely numeric versions and so rejects RS versions such as 3.11.0.RS1.
Disable that test in .nf-core.yml and run this script instead.

Checked: manifest.version (nextflow.config), template.version (.nf-core.yml),
the pipeline entity in ro-crate-metadata.json, the top CHANGELOG.md heading and,
if given via --tag (or GITHUB_REF_NAME with --use-github-ref), the git tag.

Usage: .github/scripts/check_version_consistency.py [--dir .] [--tag 3.11.0.RS1]
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path


def from_config(root):
    text = (root / "nextflow.config").read_text()
    manifest = re.search(r"^manifest\s*\{(.*?)^\}", text, re.S | re.M)
    m = re.search(r"^\s*version\s*=\s*['\"]([^'\"]+)['\"]", manifest.group(1) if manifest else "", re.M)
    return m.group(1) if m else None


def from_nfcore_yml(root):
    m = re.search(r"^template:.*?^\s+version:\s*['\"]?([^\s'\"]+)", (root / ".nf-core.yml").read_text(), re.S | re.M)
    return m.group(1) if m else None


def from_rocrate(root):
    path = root / "ro-crate-metadata.json"
    if not path.exists():
        return None
    for ent in json.loads(path.read_text()).get("@graph", []):
        if "sdPublisher" in ent and "version" in ent:
            v = ent["version"]
            return v[0] if isinstance(v, list) else v
    return None


def from_changelog(root):
    m = re.search(r"^##\s+v?(\S+)", (root / "CHANGELOG.md").read_text(), re.M)
    return m.group(1) if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=".")
    ap.add_argument("--tag", help="git tag/release name that must equal the version")
    ap.add_argument("--use-github-ref", action="store_true", help="use $GITHUB_REF_NAME as --tag (for release events)")
    args = ap.parse_args()
    root = Path(args.dir)

    found = {
        "nextflow.config manifest.version": from_config(root),
        ".nf-core.yml template.version": from_nfcore_yml(root),
        "ro-crate-metadata.json version": from_rocrate(root),
        "CHANGELOG.md top heading": from_changelog(root),
    }
    tag = args.tag or (os.environ.get("GITHUB_REF_NAME") if args.use_github_ref else None)
    if tag:
        found["git tag"] = tag

    for name, v in found.items():
        print(f"{name:40s} {v}")
    missing = [n for n, v in found.items() if v is None]
    if missing:
        sys.exit(f"ERROR: could not read version from: {', '.join(missing)}")
    if len(set(found.values())) > 1:
        sys.exit("ERROR: versions are not consistent")
    print("OK: all versions match")


if __name__ == "__main__":
    main()

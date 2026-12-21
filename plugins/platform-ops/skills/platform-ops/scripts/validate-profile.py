#!/usr/bin/env python3
"""Validate a cluster profile against the skill's schema.

Usage: validate-profile.py <path/to/profile.yaml> [--allow-unpinned]
Exit 0 = valid. Exit 1 = invalid (errors listed). Exit 2 = usage/dependency error.
By default PIN_AT_INSTALL is an error for enabled components (runbook 04+).
"""
import json
import pathlib
import sys

try:
    import jsonschema
    import yaml
except ImportError:
    sys.exit("missing dependency: pip install pyyaml jsonschema")

SCHEMA = pathlib.Path(__file__).resolve().parent.parent / "assets/intake/profile.schema.json"


def check(profile, allow_unpinned=False):
    """Return a list of human-readable errors (empty = valid)."""
    validator = jsonschema.Draft202012Validator(json.loads(SCHEMA.read_text()))
    errors = [
        f"{'.'.join(map(str, e.path)) or '<root>'}: {e.message}"
        for e in sorted(validator.iter_errors(profile), key=lambda e: list(e.path))
    ]
    if not allow_unpinned:
        for name, comp in (profile.get("components") or {}).items():
            if isinstance(comp, dict) and comp.get("enabled") and comp.get("chartVersion") == "PIN_AT_INSTALL":
                errors.append(f"components.{name}.chartVersion: not pinned yet")
    return errors


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    profile = yaml.safe_load(pathlib.Path(args[0]).read_text())
    errors = check(profile, allow_unpinned="--allow-unpinned" in argv)
    for e in errors:
        print(f"ERROR {e}")
    print("profile is valid" if not errors else f"{len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

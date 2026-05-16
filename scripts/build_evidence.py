#!/usr/bin/env python
"""Build evidence JSON files from a stored raw extraction."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from evidence import EvidenceBuilder  # noqa: E402
from storage import LocalStore  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--doc-id", required=True, help="Document id to build.")
    parser.add_argument(
        "--base-dir",
        default=str(PROJECT_ROOT),
        help="Project base directory. Defaults to this repository root.",
    )
    args = parser.parse_args()

    store = LocalStore(base_dir=args.base_dir)
    raw_payload = store.load_parsed(args.doc_id)
    bundle = EvidenceBuilder().build(raw_payload)

    store.save_blocks(args.doc_id, bundle.blocks)
    store.save_molecules(args.doc_id, bundle.molecules)
    store.save_reactions(args.doc_id, bundle.reactions)
    store.save_facts(args.doc_id, bundle.facts)

    print(json.dumps(bundle.model_dump(mode="json"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


#!/usr/bin/env python
"""Run a local ChemEvoRAG query over stored evidence."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from solver import ChemRAGSolver  # noqa: E402
from storage import LocalStore  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Question to answer from stored evidence.")
    parser.add_argument("--doc-id", action="append", default=None, help="Restrict to a doc id. Can be repeated.")
    parser.add_argument("--top-k", type=int, default=8, help="Maximum candidate evidence count.")
    parser.add_argument("--base-dir", default=str(PROJECT_ROOT), help="Project base directory.")
    args = parser.parse_args()

    solver = ChemRAGSolver(LocalStore(base_dir=args.base_dir))
    answer = solver.answer(args.query, doc_ids=args.doc_id, top_k=args.top_k)
    print(json.dumps(answer.model_dump(mode="json"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


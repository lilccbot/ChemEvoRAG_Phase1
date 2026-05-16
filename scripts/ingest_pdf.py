#!/usr/bin/env python
"""Ingest one chemistry PDF into raw extraction storage."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ingestion import PDFIngestor  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf_path", help="Path to a chemistry PDF.")
    parser.add_argument("--doc-id", default=None, help="Optional document id.")
    parser.add_argument(
        "--base-dir",
        default=str(PROJECT_ROOT),
        help="Project base directory. Defaults to this repository root.",
    )
    parser.add_argument(
        "--copy-to-raw-dir",
        action="store_true",
        help="Copy the PDF into data/raw_pdfs/{doc_id}.pdf before parsing.",
    )
    args = parser.parse_args()

    ingestor = PDFIngestor(
        base_dir=args.base_dir,
        copy_to_raw_dir=args.copy_to_raw_dir,
    )
    extraction = ingestor.ingest(args.pdf_path, doc_id=args.doc_id)
    print(json.dumps(extraction.model_dump(mode="json"), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


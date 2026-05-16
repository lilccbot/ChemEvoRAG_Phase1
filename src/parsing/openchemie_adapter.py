"""OpenChemIE parser adapter.

The adapter imports OpenChemIE lazily so the rest of the ingestion pipeline can
run even when model dependencies or weights are not installed yet.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Callable

from evidence import RawExtraction, RawExtractionItem, SourceProvenance


class OpenChemIEAdapter:
    """Wrap OpenChemIE PDF extraction behind ChemEvoRAG's RawExtraction schema."""

    parser_name = "openchemie"

    def __init__(
        self,
        external_path: str | Path | None = None,
        device: str | None = "cpu",
        enabled_methods: list[str] | None = None,
    ) -> None:
        self.external_path = Path(external_path) if external_path else _default_path()
        self.device = device
        self.enabled_methods = enabled_methods or [
            "extract_molecules_from_figures_in_pdf",
            "extract_molecules_from_text_in_pdf",
            "extract_reactions_from_figures_in_pdf",
            "extract_reactions_from_text_in_pdf",
            "extract_tables_from_pdf",
        ]

    def parse_pdf(self, pdf_path: str | Path, doc_id: str) -> RawExtraction:
        pdf = Path(pdf_path)
        try:
            model = self._build_model()
        except Exception as exc:
            return RawExtraction(
                doc_id=doc_id,
                source_file=str(pdf),
                parser_name=self.parser_name,
                status="failed",
                errors=[f"OpenChemIE initialization failed: {exc}"],
                raw_payload={"external_path": str(self.external_path)},
            )

        raw_payload: dict[str, Any] = {}
        errors: list[str] = []

        for method_name in self.enabled_methods:
            method = getattr(model, method_name, None)
            if method is None:
                errors.append(f"OpenChemIE method not found: {method_name}")
                continue

            try:
                raw_payload[method_name] = method(str(pdf))
            except Exception as exc:
                errors.append(f"{method_name} failed: {exc}")

        return self._to_raw_extraction(
            doc_id=doc_id,
            source_file=str(pdf),
            raw_payload=raw_payload,
            errors=errors,
        )

    def _build_model(self) -> Any:
        if not self.external_path.exists():
            raise FileNotFoundError(f"OpenChemIE path not found: {self.external_path}")

        external_path = str(self.external_path)
        inserted = False
        if external_path not in sys.path:
            sys.path.insert(0, external_path)
            inserted = True

        try:
            from openchemie import OpenChemIE  # type: ignore
        finally:
            if inserted:
                try:
                    sys.path.remove(external_path)
                except ValueError:
                    pass

        return OpenChemIE(device=self.device)

    def _to_raw_extraction(
        self,
        *,
        doc_id: str,
        source_file: str,
        raw_payload: dict[str, Any],
        errors: list[str],
    ) -> RawExtraction:
        molecules = self._items_from_method(
            doc_id,
            source_file,
            raw_payload,
            method_name="extract_molecules_from_figures_in_pdf",
            item_type="molecule",
        )
        molecules.extend(
            self._items_from_method(
                doc_id,
                source_file,
                raw_payload,
                method_name="extract_molecules_from_text_in_pdf",
                item_type="molecule",
            )
        )

        reactions = self._items_from_method(
            doc_id,
            source_file,
            raw_payload,
            method_name="extract_reactions_from_figures_in_pdf",
            item_type="reaction",
        )
        reactions.extend(
            self._items_from_method(
                doc_id,
                source_file,
                raw_payload,
                method_name="extract_reactions_from_text_in_pdf",
                item_type="reaction",
            )
        )

        tables = self._items_from_method(
            doc_id,
            source_file,
            raw_payload,
            method_name="extract_tables_from_pdf",
            item_type="table",
        )

        status = "success"
        if errors and raw_payload:
            status = "partial"
        elif errors:
            status = "failed"

        return RawExtraction(
            doc_id=doc_id,
            source_file=source_file,
            parser_name=self.parser_name,
            status=status,
            molecules=molecules,
            reactions=reactions,
            tables=tables,
            raw_payload=_json_safe(raw_payload),
            errors=errors,
        )

    def _items_from_method(
        self,
        doc_id: str,
        source_file: str,
        raw_payload: dict[str, Any],
        *,
        method_name: str,
        item_type: str,
    ) -> list[RawExtractionItem]:
        payload = raw_payload.get(method_name)
        if payload is None:
            return []

        if not isinstance(payload, list):
            payloads = [payload]
        else:
            payloads = payload

        items: list[RawExtractionItem] = []
        for index, item in enumerate(payloads):
            page = item.get("page") if isinstance(item, dict) else None
            items.append(
                RawExtractionItem(
                    item_id=f"{method_name}_{index:04d}",
                    doc_id=doc_id,
                    item_type=item_type,  # type: ignore[arg-type]
                    source=SourceProvenance(
                        doc_id=doc_id,
                        source_file=source_file,
                        page=page if isinstance(page, int) else None,
                    ),
                    payload=_json_safe(item),
                )
            )
        return items


def _default_path() -> Path:
    return Path(__file__).resolve().parents[2] / "external" / "OpenChemIE"


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    if hasattr(value, "tolist"):
        try:
            return value.tolist()
        except Exception:
            pass
    return repr(value)


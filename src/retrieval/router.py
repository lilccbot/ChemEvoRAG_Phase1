"""Simple local retrieval router."""

from __future__ import annotations

from evidence import EvidencePackage
from storage import LocalStore

from .entity import entity_search
from .lexical import lexical_search
from .provenance import provenance_backtrack
from .reaction import reaction_event_search


class RetrievalRouter:
    """Route a query to local retrieval channels and build an EvidencePackage."""

    def __init__(self, store: LocalStore, *, default_top_k: int = 10) -> None:
        self.store = store
        self.default_top_k = default_top_k

    def retrieve(
        self,
        query: str,
        *,
        intent: str | None = None,
        doc_ids: list[str] | None = None,
        top_k: int | None = None,
    ) -> EvidencePackage:
        resolved_intent = intent or infer_intent(query)
        limit = top_k or self.default_top_k

        if resolved_intent in {"alias_resolution", "entity_lookup"}:
            path = ["entity_retrieval", "provenance_backtracking"]
            candidates = entity_search(query, self.store, doc_ids=doc_ids, top_k=limit)
        elif resolved_intent in {"reaction_condition_query", "reaction_comparison"}:
            path = [
                "reaction_event_retrieval",
                "lexical_retrieval",
                "provenance_backtracking",
            ]
            candidates = reaction_event_search(query, self.store, doc_ids=doc_ids, top_k=limit)
            candidates.extend(
                lexical_search(query, self.store, doc_ids=doc_ids, top_k=limit)
            )
            candidates = _dedupe_candidates(candidates)[:limit]
        else:
            path = ["lexical_retrieval", "provenance_backtracking"]
            candidates = lexical_search(query, self.store, doc_ids=doc_ids, top_k=limit)

        provenance = [
            source
            for candidate in candidates
            for source in [candidate.source or provenance_backtrack(candidate.evidence_id, self.store, doc_ids=doc_ids)]
            if source is not None
        ]

        return EvidencePackage(
            query=query,
            intent=resolved_intent,  # type: ignore[arg-type]
            candidate_evidence=candidates,
            provenance=provenance,
            missing_slots=[] if candidates else ["candidate_evidence"],
            retrieval_path=path,
        )


def infer_intent(query: str) -> str:
    lowered = query.lower()
    if (
        "alias" in lowered
        or "refer to" in lowered
        or "what is" in lowered
        or "是什么" in lowered
        or "指的是" in lowered
        or "别名" in lowered
    ):
        return "alias_resolution"
    if "yield" in lowered or "reaction" in lowered:
        return "reaction_comparison" if "highest" in lowered or "compare" in lowered else "reaction_condition_query"
    return "paper_local_question"


def _dedupe_candidates(candidates):
    seen: set[tuple[str, str]] = set()
    result = []
    for candidate in candidates:
        key = (candidate.evidence_type, candidate.evidence_id)
        if key in seen:
            continue
        seen.add(key)
        result.append(candidate)
    return result

import json
import subprocess
from pathlib import Path

from evidence import MoleculeCard
from solver import ChemRAGSolver, ROMAAdapter
from storage import LocalStore


def test_solver_returns_uncertainty_when_no_evidence(tmp_path):
    solver = ChemRAGSolver(LocalStore(base_dir=tmp_path))

    answer = solver.answer("What is DCHA?")

    assert answer.confidence == 0.0
    assert answer.supporting_evidence == []
    assert "No candidate evidence" in answer.uncertainty


def test_solver_answers_from_local_retrieved_evidence(tmp_path):
    store = LocalStore(base_dir=tmp_path)
    store.save_molecules(
        "paper_001",
        [
            MoleculeCard(
                molecule_card_id="mol_001",
                doc_id="paper_001",
                names=["DCHA"],
                aliases=["dicyclohexylamine"],
            )
        ],
    )
    solver = ChemRAGSolver(store)

    answer = solver.answer("What is DCHA?")

    assert answer.supporting_evidence
    assert answer.involved_entities == ["mol_001"]
    assert "DCHA" in answer.answer
    assert answer.retrieval_path == ["entity_retrieval", "provenance_backtracking"]


def test_roma_adapter_reports_availability():
    adapter = ROMAAdapter("/root/ROMA")

    assert adapter.available() is True


def test_run_query_script_outputs_grounded_answer_json(tmp_path):
    store = LocalStore(base_dir=tmp_path)
    store.save_molecules(
        "paper_001",
        [
            MoleculeCard(
                molecule_card_id="mol_001",
                doc_id="paper_001",
                names=["DCHA"],
                aliases=["dicyclohexylamine"],
            )
        ],
    )
    project_root = Path(__file__).resolve().parents[1]

    result = subprocess.run(
        [
            "/root/miniconda3/bin/conda",
            "run",
            "-n",
            "chemevorag-phase1",
            "python",
            str(project_root / "scripts" / "run_query.py"),
            "What is DCHA?",
            "--base-dir",
            str(tmp_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )

    payload = json.loads(result.stdout)
    assert payload["supporting_evidence"][0]["evidence_id"] == "mol_001"
    assert payload["confidence"] > 0

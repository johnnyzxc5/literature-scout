import pytest

from tools import llm, tool_aduana, tool_judge


def test_invalid_integrity_decision_is_not_cached_as_rejection(monkeypatch):
    monkeypatch.setattr(llm, "generate", lambda **kwargs: {"response": "Disapprove\nAmbiguous label"})
    with pytest.raises(RuntimeError, match="Invalid integrity"):
        tool_aduana.agente_aduanero("Venue", "Publisher", 0, "article", "", "", "Text", "", "model")


def test_invalid_relevance_decision_is_not_treated_as_approval(monkeypatch):
    monkeypatch.setattr(llm, "generate", lambda **kwargs: {"response": "NOT_APPROVED\nInsufficient evidence"})
    oracle = tool_judge.OraculoNotebookLM([])
    with pytest.raises(RuntimeError, match="Invalid relevance"):
        tool_judge.agente_juez("Example", "<abstract>Example</abstract>", "irrelevant", "control", "model", oracle)


def test_inference_connection_failure_aborts_screening(monkeypatch):
    def fail(**kwargs):
        raise ConnectionError("simulated inference failure")
    monkeypatch.setattr(llm, "generate", fail)
    with pytest.raises(RuntimeError, match="Local inference failed"):
        tool_judge.agente_auditor("Example", "Aprobar", "irrelevant", "control", "model")

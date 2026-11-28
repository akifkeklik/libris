"""
Assistant pre-grades help a reviewer, never stand in for one.

data/rag_review_assist.csv holds grades an LLM gave by following evaluation/REVIEW_GUIDE.md. These
tests pin that they cannot become human judgments: `apply` ignores them, nothing counts as human
verified because of them, and every row names its labeller.
"""

import csv

import pytest
from backend.evaluation.retrieval import Catalog
from backend.scripts import rag_review
from backend.scripts.run_rag_quality_eval import human_grades, load_judgment_rows


@pytest.fixture(scope="module")
def assist_rows():
    with open(rag_review.ASSIST, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def test_every_pre_grade_is_valid_and_names_a_machine_labeller(assist_rows):
    assert assist_rows
    for r in assist_rows:
        assert r["assistant_grade"] in ("0", "1", "2")
        assert r["assistant"].startswith("llm:"), r


def test_pre_grades_cover_the_queue_rows_they_were_made_for(assist_rows):
    with open(rag_review.QUEUE, encoding="utf-8", newline="") as f:
        queue = {(r["intent"], r["isbn"]) for r in csv.DictReader(f)}
    assert {(r["intent"], r["isbn"]) for r in assist_rows} <= queue


def test_queue_keeps_pre_grades_out_of_the_human_columns():
    with open(rag_review.QUEUE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert "assistant_grade" in rows[0]
    assert all(not r["human_grade"].strip() and not r["reviewed_by"].strip() for r in rows)


def test_apply_does_not_turn_pre_grades_into_human_grades(tmp_path, monkeypatch):
    """A queue row with only an assistant grade is not applied."""
    queue = tmp_path / "queue.csv"
    judgments = tmp_path / "judgments.csv"
    with open(rag_review.QUEUE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    with open(queue, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rag_review.QUEUE_FIELDS)
        w.writeheader()
        w.writerows(rows)
    original = load_judgment_rows()
    with open(judgments, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(original[0]))
        w.writeheader()
        w.writerows(original)
    monkeypatch.setattr(rag_review, "QUEUE", str(queue))
    monkeypatch.setattr(rag_review, "JUDGMENTS", str(judgments))
    rag_review.apply(None)
    with open(judgments, encoding="utf-8", newline="") as f:
        after = list(csv.DictReader(f))
    assert not any(r["human_grade"].strip() for r in after)


def test_no_intent_is_human_verified_by_pre_grades_alone():
    assert human_grades(load_judgment_rows(), Catalog()) == {}

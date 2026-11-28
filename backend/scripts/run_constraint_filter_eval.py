"""
Offline before/after measurement of the page/year constraint filter on the multi_constraint
queries of the RAG evaluation set.

    python -m backend.scripts.run_constraint_filter_eval

Runs the production ProcessRagQueryUseCase with the real BookRecommender (data/books.csv). The
exported vector snapshot (evaluation/cache/book_embeddings.npz) stands in for the pgvector RPC
(exact cosine top 100) and cached Gemini query vectors (evaluation/cache/rag_eval_query_embeddings.npz)
stand in for the embedding call. The LLM is not called, so no network and no cost. "before"
disables the parser, "after" is the shipped code. Writes evaluation/reports/constraint_filter_eval.json.

Besides the label-based metrics it reports `satisfy`: the share of returned books that meet the
query's own limits. It needs no relevance labels, which matters here: the multi_constraint labels
are automatic candidates built from the same page/year rule the filter applies.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from unittest.mock import MagicMock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import backend.application.use_cases.ai_rag as rag  # noqa: E402
from backend.domain.query_constraints import QueryConstraints, parse_query_constraints  # noqa: E402
from backend.evaluation.retrieval import Catalog  # noqa: E402
from backend.infrastructure.ml.recommender import BookRecommender  # noqa: E402
from backend.scripts.run_rag_quality_eval import load_dataset, retrieval_metrics  # noqa: E402
from backend.utils.preprocess import extract_year  # noqa: E402

BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SNAPSHOT = os.path.join(BACKEND, "evaluation", "cache", "book_embeddings.npz")
QUERY_VECTORS = os.path.join(BACKEND, "evaluation", "cache", "rag_eval_query_embeddings.npz")
CATALOG = os.path.join(BACKEND, "data", "books.csv")
REPORT = os.path.join(BACKEND, "evaluation", "reports", "constraint_filter_eval.json")


def main() -> None:
    logging.disable(logging.WARNING)
    catalog = Catalog()
    snap = np.load(SNAPSHOT, allow_pickle=True)
    matrix = snap["vectors"].astype(np.float32)
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True)
    snap_isbns = [str(x) for x in snap["isbns"]]
    qv = np.load(QUERY_VECTORS, allow_pickle=True)
    query_vectors = dict(zip([str(i) for i in qv["ids"]], qv["vectors"]))

    recommender = BookRecommender()
    recommender.load_data(CATALOG)
    recommender.fit()

    current = {"vec": None}

    def match(_embedding, limit=100):
        q = np.asarray(current["vec"], np.float32)
        q /= np.linalg.norm(q)
        scores = matrix @ q
        return {snap_isbns[i]: float(scores[i]) for i in np.argsort(-scores)[:limit]}

    def use_case():
        emb, port, repo, enrich, llm = (MagicMock() for _ in range(5))
        emb.embed_query.side_effect = lambda _q: list(current["vec"])
        port.match_query_embeddings.side_effect = match
        repo.get_user_interactions.return_value = []
        enrich.enrich.side_effect = lambda books: books
        llm.generate_response.return_value = None
        return rag.ProcessRagQueryUseCase(emb, port, repo, recommender, enrich, llm)

    pages, years = {}, {}
    for _, row in catalog.df.iterrows():
        try:
            pages[row["isbn13"]] = int(float(row["page_count"] or 0))
        except ValueError:
            pages[row["isbn13"]] = 0
        years[row["isbn13"]] = extract_year(str(row["published_date"]).split(".")[0])

    queries = [q for q in load_dataset()["queries"] if q.get("category") == "multi_constraint"]
    shipped = rag.parse_query_constraints
    report = {"queries": len(queries), "systems": {}}
    try:
        for name, parser in (("before", lambda _q: QueryConstraints()), ("after", shipped)):
            rag.parse_query_constraints = parser
            rows = []
            for q in queries:
                current["vec"] = query_vectors[q["id"]]
                top = [b["isbn13"] for b in use_case().execute(q["text"])["referenced_books"]][:5]
                grades = {catalog.work_of[i]: 1 for i in q["expected_isbns"] if i in catalog.work_of}
                m = retrieval_metrics(top, grades, catalog, list_size=5)
                limits = parse_query_constraints(q["text"])
                satisfied = sum(limits.matches(pages.get(i, 0), years.get(i, 0)) for i in top)
                rows.append({"id": q["id"], "constraints": limits.to_dict(), "returned": top,
                             "hit@5": m["hit@5"], "ndcg@5": round(m["ndcg@5"], 3),
                             "satisfy": round(satisfied / max(1, len(top)), 2)})
            mean = {k: round(float(np.mean([r[k] for r in rows])), 3) for k in ("hit@5", "ndcg@5", "satisfy")}
            report["systems"][name] = {"mean": mean, "per_query": rows}
    finally:
        rag.parse_query_constraints = shipped

    with open(REPORT, "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=2, ensure_ascii=False)
    for name, system in report["systems"].items():
        print(name, system["mean"])
    print("wrote", os.path.relpath(REPORT))


if __name__ == "__main__":
    main()

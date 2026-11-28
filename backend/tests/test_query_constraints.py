"""
Explicit page/year limits in Ask AI queries are hard filters, not hints.

The live evaluation measured multi_constraint queries at nDCG@5 0.022: embeddings do not apply
"under 300 pages" or "published after 2000". These tests pin the parser (EN/TR/DE, no invented
thresholds, no false positives on titles such as "1984") and the contract that a constrained
query only returns books that meet the limits, from the semantic candidates.
"""

from unittest.mock import MagicMock

import pandas as pd
import pytest
from backend.application.use_cases.ai_rag import ProcessRagQueryUseCase
from backend.domain.query_constraints import QueryConstraints, parse_query_constraints
from backend.infrastructure.ml.recommender import BookRecommender
from backend.utils.preprocess import preprocess_dataframe


@pytest.mark.parametrize("query, expected", [
    ("A Stephen King book under 300 pages", {"max_pages": 299}),
    ("300 sayfadan kısa bir Stephen King kitabı", {"max_pages": 299}),
    ("120 sayfadan kısa bir şiir kitabı", {"max_pages": 119}),
    ("at most 250 pages", {"max_pages": 250}),
    ("200 pages or less", {"max_pages": 200}),
    ("en fazla 250 sayfa", {"max_pages": 250}),
    ("Bücher unter 200 Seiten", {"max_pages": 199}),
    ("at least 500 pages", {"min_pages": 500}),
    ("over 1,000 pages", {"min_pages": 1001}),
    ("500 sayfadan uzun bir roman", {"min_pages": 501}),
    ("A history book about Rome published after 2000", {"min_year": 2001}),
    ("2000'den sonra yayımlanmış Roma tarihi kitabı", {"min_year": 2001}),
    ("2010 sonrası bilim kurgu", {"min_year": 2011}),
    ("since 2015", {"min_year": 2015}),
    ("published before 1950", {"max_year": 1949}),
    ("1950'den önce yazılmış romanlar", {"max_year": 1949}),
    ("Romane nach 2005", {"min_year": 2006}),
    ("between 1950 and 1970", {"min_year": 1950, "max_year": 1970}),
    ("1990 ile 2000 arasında", {"min_year": 1990, "max_year": 2000}),
    ("novels from the 1990s", {"min_year": 1990, "max_year": 1999}),
    ("1990'lı yıllarda yazılmış romanlar", {"min_year": 1990, "max_year": 1999}),
    ("Romane aus den 1980er Jahren", {"min_year": 1980, "max_year": 1989}),
    ("a novel published in 2005", {"min_year": 2005, "max_year": 2005}),
    ("Bücher unter 200 Seiten nach 2005", {"max_pages": 199, "min_year": 2006}),
])
def test_explicit_limits_are_read(query, expected):
    assert parse_query_constraints(query).to_dict() == expected


@pytest.mark.parametrize("query", [
    "1984 by George Orwell",
    "books like 1984",
    "Fahrenheit 451",
    "a short novel",           # vague words are left to semantic retrieval
    "kısa bir roman öner",
    "recent science fiction",
    "yeni çıkan kitaplar",
    "",
    None,
])
def test_no_limit_is_invented(query):
    assert parse_query_constraints(query).is_empty


def test_contradictory_bounds_filter_nothing():
    c = parse_query_constraints("published after 2010 and before 1990")
    assert not c.has_years


def test_unknown_metadata_never_satisfies_a_bound():
    c = QueryConstraints(max_pages=299, min_year=2001)
    assert c.matches(250, 2005)
    assert not c.matches(0, 2005)       # page count unknown
    assert not c.matches(250, 0)        # year unknown
    assert not c.matches(300, 2005)
    assert not c.matches(250, 2001 - 1)
    assert QueryConstraints().matches(0, 0)


# ── Ranking contract ────────────────────────────────────────────────────────

BOOKS = [
    # isbn, title, author, pages, year
    ("9780000000201", "Long Horror", "Stephen King", 1100, 1986),
    ("9780000000202", "Short Horror", "Stephen King", 180, 1990),
    ("9780000000203", "Novella Horror", "Stephen King", 240, 2005),
    ("9780000000204", "Unknown Length Horror", "Stephen King", 0, 1999),
    ("9780000000205", "Popular Short Cookbook", "Dee Cook", 150, 2010),
]


@pytest.fixture
def recommender():
    rec = BookRecommender()
    rec.engine.df = preprocess_dataframe(pd.DataFrame([
        dict(isbn13=i, title=t, authors=a, categories="Fiction", description=f"{t} horror story",
             page_count=p, published_date=str(y) if y else "", average_rating=4.0,
             # The cookbook is far more popular, so only the filters keep it out.
             ratings_count=1_000_000 if "Cookbook" in t else 100)
        for i, t, a, p, y in BOOKS]))
    rec.fit()
    return rec


SEMANTIC = {"9780000000201": 0.90, "9780000000202": 0.80, "9780000000203": 0.70, "9780000000204": 0.65}


def _use_case(recommender, scores=SEMANTIC):
    emb = MagicMock()
    emb.embed_query.return_value = [0.1, 0.2]
    port = MagicMock()
    port.match_query_embeddings.return_value = dict(scores)
    repo = MagicMock()
    repo.get_user_interactions.return_value = []
    enrich = MagicMock()
    enrich.enrich.side_effect = lambda books: books
    llm = MagicMock()
    llm.generate_response.return_value = None
    return ProcessRagQueryUseCase(emb, port, repo, recommender, enrich, llm)


def test_recommender_drops_books_outside_the_limits(recommender):
    recs = recommender.recommend(top_n=5, use_diversity=False, semantic_scores=SEMANTIC,
                                 constraints=QueryConstraints(max_pages=299))
    assert [r["isbn13"] for r in recs] == ["9780000000202", "9780000000203"]


def test_popularity_cannot_bring_in_an_off_topic_book_that_fits_the_numbers(recommender):
    """The cookbook fits "under 300 pages" and is very popular, but had no vector score."""
    recs = recommender.recommend(top_n=5, use_diversity=False, semantic_scores=SEMANTIC,
                                 constraints=QueryConstraints(max_pages=299))
    assert "9780000000205" not in {r["isbn13"] for r in recs}


def test_year_limit_uses_publication_year(recommender):
    recs = recommender.recommend(top_n=5, use_diversity=False, semantic_scores=SEMANTIC,
                                 constraints=QueryConstraints(min_year=2001))
    assert [r["isbn13"] for r in recs] == ["9780000000203"]


def test_without_limits_ranking_is_unchanged(recommender):
    a = recommender.recommend(top_n=5, use_diversity=False, semantic_scores=SEMANTIC)
    b = recommender.recommend(top_n=5, use_diversity=False, semantic_scores=SEMANTIC,
                              constraints=QueryConstraints())
    assert [r["isbn13"] for r in a] == [r["isbn13"] for r in b]


def test_ask_ai_applies_the_limits_and_reports_them(recommender):
    uc = _use_case(recommender)
    res = uc.execute("A Stephen King horror book under 300 pages")
    isbns = [b["isbn13"] for b in res["referenced_books"]]
    assert isbns and set(isbns) <= {"9780000000202", "9780000000203"}
    assert res["metrics"]["query_constraints"] == {"max_pages": 299}


def test_ask_ai_without_limits_reports_none(recommender):
    uc = _use_case(recommender)
    res = uc.execute("A Stephen King horror book")
    assert "query_constraints" not in res["metrics"]

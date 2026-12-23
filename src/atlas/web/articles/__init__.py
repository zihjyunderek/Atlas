"""The five study pages, one form: abstract, 1 background, 2 analysis, 3 findings, 4 data and sources.

Each module returns an Article in the language being built. Numbers are read from the study's own tables, and
an assertion guards every sentence whose wording depends on them, so a new data run that changes a finding
stops the build.
"""

from collections.abc import Callable

from atlas.web.articles import cancellations, ceiling, prices, stocks, volume
from atlas.web.articles.parts import Article, body

ARTICLES: dict[str, Callable[[], Article]] = {
    "volume-falls-first": volume.article,
    "the-ten-million-ceiling": ceiling.article,
    "the-cancellation-cohorts": cancellations.article,
    "stocks-up-homes-down": stocks.article,
    "prices-rents-and-yields": prices.article,
}

__all__ = ["ARTICLES", "Article", "body"]

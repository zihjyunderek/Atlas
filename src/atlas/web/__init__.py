"""The Atlas website: static pages in Chinese and English, built from the studies' tables and the data items.

    lang.py       the language being built, and t(english, chinese)
    charts.py     charts and district shapes as SVG text
    figures.py    the studies' tables read once, and the figures used on more than one page
    articles.py   the five study pages
    pages.py      Home, Data, Studies, the page frame, the sitemap and the font; main() writes web/
    style.css     the styles; the rules that depend on the list of markets are added at build time

Run with `uv run python web/build.py`. The scripts the pages load are in web/assets/.
"""

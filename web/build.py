"""Build the Atlas website into this folder: `uv run python web/build.py`, after a study or the data items rerun.

The builder is in src/atlas/web/ (pages.py says what it writes); .github/workflows/pages.yml publishes this folder.
"""

from atlas.web.pages import main

if __name__ == "__main__":
    main()

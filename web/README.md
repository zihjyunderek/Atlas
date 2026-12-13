# web

The atlas website, built on Derek's Astro-template (phase 2): one page per study, maps drawn from vector tiles exported from PostGIS at build time, so the public site is static and holds no database credentials. The full local stack (FastAPI and a tile server on PostGIS) runs natively on this computer: PostgreSQL + PostGIS per `docs/database_setup.md`, the API and tile server as `uv run` processes.

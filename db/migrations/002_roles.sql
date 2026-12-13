-- 002_roles.sql: least privilege. Applications never connect as the owner.
--   atlas_reader  read-only (API, web exports)
--   atlas_writer  loads open data into the tables; cannot change the schema
-- Login roles are created at deploy time with passwords from the environment, e.g.
--   CREATE ROLE atlas_api LOGIN PASSWORD '...' IN ROLE atlas_reader;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

CREATE ROLE atlas_reader NOLOGIN;
CREATE ROLE atlas_writer NOLOGIN;

GRANT USAGE ON SCHEMA atlas TO atlas_reader, atlas_writer;
GRANT SELECT ON ALL TABLES IN SCHEMA atlas TO atlas_reader;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA atlas TO atlas_writer;
GRANT USAGE ON ALL SEQUENCES IN SCHEMA atlas TO atlas_writer;

ALTER DEFAULT PRIVILEGES IN SCHEMA atlas GRANT SELECT ON TABLES TO atlas_reader;
ALTER DEFAULT PRIVILEGES IN SCHEMA atlas GRANT SELECT, INSERT, UPDATE ON TABLES TO atlas_writer;
ALTER DEFAULT PRIVILEGES IN SCHEMA atlas GRANT USAGE ON SEQUENCES TO atlas_writer;

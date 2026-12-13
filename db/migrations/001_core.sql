-- 001_core.sql: the atlas schema on PostgreSQL + PostGIS.
-- Geometries are stored in TWD97 / TM2 zone 121 (EPSG:3826), metres, so distances and areas
-- are computed in a projected system; web maps reproject to EPSG:4326 on the way out.

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS atlas;

CREATE TABLE atlas.village (
    village_code   text PRIMARY KEY,                       -- MOI village code
    county         text NOT NULL,
    town           text NOT NULL,
    village        text NOT NULL,
    geom           geometry(MultiPolygon, 3826) NOT NULL,
    source_date    date NOT NULL
);

CREATE TABLE atlas.population (
    village_code   text NOT NULL REFERENCES atlas.village,
    period         date NOT NULL,                          -- first day of the month
    population     integer NOT NULL CHECK (population >= 0),
    aged_65_plus   integer CHECK (aged_65_plus >= 0),
    households     integer CHECK (households >= 0),
    PRIMARY KEY (village_code, period)
);

CREATE TABLE atlas.transaction (
    transaction_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    city              text NOT NULL,
    district          text NOT NULL,
    trade_date        date NOT NULL,
    building_type     text,
    building_area_m2  double precision NOT NULL CHECK (building_area_m2 > 0),
    total_price       bigint NOT NULL CHECK (total_price > 0),
    unit_price_m2     double precision,
    building_age_years double precision,
    village_code      text REFERENCES atlas.village,       -- filled once geocoded
    geom              geometry(Point, 3826),                -- null until geocoded
    source_season     text NOT NULL                         -- e.g. '113S2', for lineage
);

CREATE TABLE atlas.station (
    station_id     text PRIMARY KEY,
    name           text NOT NULL,
    mode           text NOT NULL CHECK (mode IN ('metro', 'rail', 'bus', 'light_rail')),
    operator       text NOT NULL,
    geom           geometry(Point, 3826) NOT NULL
);

CREATE TABLE atlas.facility (
    facility_id    text PRIMARY KEY,
    name           text NOT NULL,
    kind           text NOT NULL,                           -- e.g. 'hospital', 'clinic'
    geom           geometry(Point, 3826) NOT NULL
);

CREATE INDEX village_geom ON atlas.village USING gist (geom);
CREATE INDEX transaction_geom ON atlas.transaction USING gist (geom);
CREATE INDEX transaction_date ON atlas.transaction (trade_date);
CREATE INDEX station_geom ON atlas.station USING gist (geom);
CREATE INDEX facility_geom ON atlas.facility USING gist (geom);

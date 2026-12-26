#!/usr/bin/env bash
set -u
export PGPASSWORD=spatialai
psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -X -v ON_ERROR_STOP=1 <<'SQL'
DROP TABLE IF EXISTS s20_probe;
CREATE TABLE s20_probe (
  entry_id integer NOT NULL,
  x double precision NOT NULL,
  y double precision NOT NULL,
  geom geometry(Point, 0) NOT NULL);
INSERT INTO s20_probe
SELECT g, random() * 360 - 180, random() * 180 - 90,
  ST_SetSRID(ST_MakePoint(random() * 360 - 180, random() * 180 - 90), 0)
FROM generate_series(1, 50000) g;
CREATE INDEX s20_probe_gist ON s20_probe USING GIST (geom);
ANALYZE s20_probe;
EXPLAIN (ANALYZE, BUFFERS)
SELECT entry_id, x, y FROM s20_probe
WHERE ST_DWithin(geom, ST_SetSRID(ST_MakePoint(10.0, 20.0), 0), 1.0);
EXPLAIN (ANALYZE, BUFFERS)
SELECT entry_id, x, y FROM s20_probe
ORDER BY geom <-> ST_SetSRID(ST_MakePoint(10.0, 20.0), 0) LIMIT 1;
DROP TABLE s20_probe;
SQL
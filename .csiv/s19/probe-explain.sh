#!/usr/bin/env bash
set -u
export PGPASSWORD=spatialai
psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -X -v ON_ERROR_STOP=1 <<'SQL'
CREATE TEMP TABLE s19_probe(id integer, geog geography(Point,4326));
INSERT INTO s19_probe
SELECT g, ST_SetSRID(ST_MakePoint((random()*360-180), (random()*180-90)),4326)::geography
FROM generate_series(1,50000) g;
CREATE INDEX s19_probe_gist ON s19_probe USING GIST (geog);
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM s19_probe
WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(10.0, 20.0),4326)::geography, 100000.0, true);
EXPLAIN (ANALYZE, BUFFERS)
SELECT id FROM s19_probe
ORDER BY geog <-> ST_SetSRID(ST_MakePoint(10.0, 20.0),4326)::geography LIMIT 1;
SQL

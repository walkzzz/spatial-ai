#!/usr/bin/env bash
set -u
export PGPASSWORD=spatialai
PSQL="psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -v ON_ERROR_STOP=1 -X"
echo "=== version ==="
$PSQL -c "SELECT version(); SELECT postgis_full_version();"
echo "=== spheroid vs sphere ==="
$PSQL -c "SELECT ST_Distance(ST_SetSRID(ST_MakePoint(0,0),4326)::geography, ST_SetSRID(ST_MakePoint(1,0),4326)::geography, false) AS eq_sphere, ST_Distance(ST_SetSRID(ST_MakePoint(0,0),4326)::geography, ST_SetSRID(ST_MakePoint(1,0),4326)::geography, true) AS eq_spheroid, ST_Distance(ST_SetSRID(ST_MakePoint(60,60),4326)::geography, ST_SetSRID(ST_MakePoint(61,60),4326)::geography, false) AS hi_sphere, ST_Distance(ST_SetSRID(ST_MakePoint(60,60),4326)::geography, ST_SetSRID(ST_MakePoint(61,60),4326)::geography, true) AS hi_spheroid;"
echo "=== knn operator semantics ==="
$PSQL -c "WITH q AS (SELECT ST_SetSRID(ST_MakePoint(60.5,60),4326)::geography g) SELECT ST_Distance(ST_SetSRID(ST_MakePoint(60,60),4326)::geography, q.g, false) AS sphere, ST_Distance(ST_SetSRID(ST_MakePoint(60,60),4326)::geography, q.g, true) AS spheroid, (ST_SetSRID(ST_MakePoint(60,60),4326)::geography <-> q.g) AS knn FROM q;"
echo "=== dwithin spheroid behavior ==="
$PSQL -c "WITH p AS (SELECT ST_SetSRID(ST_MakePoint(1,0),4326)::geography g), q AS (SELECT ST_SetSRID(ST_MakePoint(0,0),4326)::geography g) SELECT ST_DWithin(p.g, q.g, 111000, true) AS spheroid_111000, ST_DWithin(p.g, q.g, 111320, true) AS spheroid_111320, ST_DWithin(p.g, q.g, 111196, false) AS sphere_111196 FROM p,q;"
echo "=== explain with 50k random points ==="
$PSQL <<'SQL'
CREATE TEMP TABLE s19_probe(id integer, geog geography(Point,4326));
INSERT INTO s19_probe
SELECT g, ST_SetSRID(ST_MakePoint((random()*360-180), (random()*180-90)),4326)::geography
FROM generate_series(1,50000) g;
CREATE INDEX s19_probe_gist ON s19_probe USING GIST (geog);
ANALYZE s19_probe;
EXPLAIN (ANALYZE BUFFERS)
SELECT id FROM s19_probe
WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(10.0, 20.0),4326)::geography, 100000.0, true);
EXPLAIN (ANALYZE BUFFERS)
SELECT id FROM s19_probe
ORDER BY geog <-> ST_SetSRID(ST_MakePoint(10.0, 20.0),4326)::geography LIMIT 1;
SQL
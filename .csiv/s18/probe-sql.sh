#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  pg_ctlcluster 16 main start >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do
    pg_isready -h 127.0.0.1 -p 5432 -q && break
    sleep 1
  done
fi
pg_isready -h 127.0.0.1 -p 5432
export PGPASSWORD=spatialai
psql -h 127.0.0.1 -U spatialai -d spatialai_test -At -F '|' <<'SQL'
SELECT postgis_version();
SELECT ST_Distance(ST_SetSRID(ST_MakePoint(0,0),4326)::geography, ST_SetSRID(ST_MakePoint(1,0),4326)::geography, false) AS sphere_1deg,
       ST_Distance(ST_SetSRID(ST_MakePoint(0,0),4326)::geography, ST_SetSRID(ST_MakePoint(1,0),4326)::geography, true) AS spheroid_1deg;
SELECT ST_AsText('POINT(1 2)'::geography), ST_SRID('SRID=4326;POINT(1 2)'::geography);
DROP TABLE IF EXISTS probe_geo;
CREATE TEMP TABLE probe_geo (entry_id integer, lon double precision, lat double precision, geog geography(Point,4326));
COPY probe_geo (entry_id, lon, lat, geog) FROM STDIN WITH (FORMAT text);
1	0	0	POINT(0 0)
2	1	0	SRID=4326;POINT(1 0)
\.
SELECT entry_id, ST_SRID(geog), ST_X(geog::geometry), ST_Y(geog::geometry) FROM probe_geo ORDER BY entry_id;
SELECT entry_id FROM probe_geo WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(0,0),4326)::geography, 112000, false) ORDER BY entry_id;
SELECT entry_id FROM probe_geo WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(0,0),4326)::geography, 111000, false) ORDER BY entry_id;
SELECT entry_id, geog <-> ST_SetSRID(ST_MakePoint(0.2,0),4326)::geography AS d FROM probe_geo ORDER BY geog <-> ST_SetSRID(ST_MakePoint(0.2,0),4326)::geography LIMIT 1;
SQL
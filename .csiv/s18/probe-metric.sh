#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
if ! pg_isready -h 127.0.0.1 -p 5432 -q; then
  (cd /mnt/c/Windows/System32 && ./wsl.exe -u root -e bash /mnt/d/forWorkbuddy/spatial-ai/.csiv/s18/setup-db.sh) >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do pg_isready -h 127.0.0.1 -p 5432 -q && break; sleep 1; done
fi
export PGPASSWORD=spatialai
psql -h 127.0.0.1 -U spatialai -d spatialai_test -At -F '|' <<'SQL'
DROP TABLE IF EXISTS dbg_geo;
CREATE TEMP TABLE dbg_geo (id int, lon double precision, lat double precision, geog geography(Point,4326));
INSERT INTO dbg_geo VALUES
 (1,0,0,'POINT(0 0)'),(2,1,0,'POINT(1 0)'),(3,0,1,'POINT(0 1)'),(4,60,10,'POINT(60 10)'),(5,60,11,'POINT(60 11)');
SELECT 'dist0', id, ST_Distance(geog, ST_SetSRID(ST_MakePoint(0,0),4326)::geography, false) FROM dbg_geo ORDER BY id;
SELECT 'dist60', id, ST_Distance(geog, ST_SetSRID(ST_MakePoint(60,10),4326)::geography, false) FROM dbg_geo WHERE id IN (4,5) ORDER BY id;
SELECT 'r111000', id FROM dbg_geo WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(0,0),4326)::geography, 111000, false) ORDER BY id;
SELECT 'r111196', id FROM dbg_geo WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(0,0),4326)::geography, 111196.000001, false) ORDER BY id;
SELECT 'r55000', id FROM dbg_geo WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(60,10),4326)::geography, 55000, false) ORDER BY id;
SELECT 'r56000', id FROM dbg_geo WHERE ST_DWithin(geog, ST_SetSRID(ST_MakePoint(60,10),4326)::geography, 56000, false) ORDER BY id;
SELECT 'nearest', id FROM dbg_geo ORDER BY geog <-> ST_SetSRID(ST_MakePoint(0.2,0),4326)::geography LIMIT 1;
SQL
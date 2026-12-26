#!/usr/bin/env bash
set -u
cd /mnt/d/forWorkbuddy/spatial-ai || exit 1
EV=.csiv/s20/evidence
export PGPASSWORD=spatialai
psql -h 127.0.0.1 -p 5432 -U spatialai -d spatialai_test -X -v ON_ERROR_STOP=1 > "$EV/env-probe.log" 2>&1 <<'SQL'
SELECT postgis_version();
DROP TABLE IF EXISTS s20_probe_isolation;
CREATE TABLE s20_probe_isolation (
  entry_id integer NOT NULL,
  x double precision NOT NULL,
  y double precision NOT NULL,
  geom geometry(Point, 0) NOT NULL);
CREATE INDEX s20_probe_isolation_gist ON s20_probe_isolation USING GIST (geom);
BEGIN;
INSERT INTO s20_probe_isolation VALUES (1, 0.0, 0.0, ST_SetSRID(ST_MakePoint(0.0, 0.0), 0));
INSERT INTO s20_probe_isolation VALUES (2, 1.0, 0.0, ST_SetSRID(ST_MakePoint(1.0, 0.0), 0));
SELECT count(*) AS in_tx_rows FROM s20_probe_isolation;
ROLLBACK;
SELECT count(*) AS after_rollback_rows FROM s20_probe_isolation;
BEGIN;
INSERT INTO s20_probe_isolation VALUES (3, 2.0, 0.0, ST_SetSRID(ST_MakePoint(2.0, 0.0), 0));
COMMIT;
SELECT count(*) AS after_commit_rows FROM s20_probe_isolation;
DROP TABLE s20_probe_isolation;
SQL
cat "$EV/env-probe.log"
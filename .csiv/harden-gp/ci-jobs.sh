#!/usr/bin/env bash
set -u
cd /d/forWorkbuddy/spatial-ai || exit 90
gh run view 51593239050 -R walkzzz/spatial-ai --json jobs -q '.jobs[] | .name + " => " + .conclusion' | tee -a .csiv/harden-gp/evidence/remote-ci.txt
#!/bin/bash
# Standbilder: stills.sh <groesse> <spp> 3:20,70 4:100 ...   (PY=python)
cd "$(dirname "$0")"; z=$1; p=$2; shift 2
for a in "$@"; do F=${a#*:} timeout 900 ${PY:-python3} scene.py s${a%%:*} $z $p 2>&1 | grep -E "^F |Error|line |Trace" ; done

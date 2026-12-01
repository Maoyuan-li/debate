#!/bin/sh
# Reproduce stage 1 of decision_limits_pilot_v1 (no paid model calls). Run from the project root.
# build_corpus.py reads the SEC cache and fetches missing SEC filings (free, under 10 requests per second);
# it needs SEC_USER_AGENT in .env. Everything else is offline.
set -e
E=experiments/decision_limits_pilot_v1
python3 -m pytest -q $E/tests/
python3 $E/scripts/acceptance_anomalies.py
python3 $E/scripts/build_corpus.py
python3 $E/scripts/locate_gold.py
python3 $E/scripts/analyze.py
python3 $E/scripts/make_tables.py > /dev/null

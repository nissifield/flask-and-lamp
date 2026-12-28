#!/usr/bin/env bash
# Run inside the pinned Playwright Python v1.66.1-noble container.
set -eu
export PYTHONDONTWRITEBYTECODE=1
python3 -m pip install --disable-pip-version-check playwright==1.66.1
for browser in chromium firefox webkit; do
  for suite in family teach_week planning invitation term_two term_three assessment providers_page providers parent launcher dns requests_browser activity_browser; do
    echo "Running $suite on $browser"
    LAMP_BROWSER="$browser" python3 "tests/$suite.py"
  done
done

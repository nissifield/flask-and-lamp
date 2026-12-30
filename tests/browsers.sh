#!/usr/bin/env bash
# Run inside the pinned Playwright Python v1.66.1-noble container.
set -eu
export PYTHONDONTWRITEBYTECODE=1
python3 -m pip install --disable-pip-version-check playwright==1.66.1
for browser in chromium firefox webkit; do
  for suite in themes wizard_browser office_start office_planner educator_demo private_fields pdf_practice australia adult_transfer linked_evidence marking day_sheet coop day_evidence state_review learning_sequence area_review teaching_links period_report victoria_plan evidence_review recovery_files recovery_check creek_study my_lamp_day family start_page bridge_pilot pilot_scorecard mixed_age mixed_week planner_access paperwork worksheets_local teach_week planning invitation term_two term_three term_four year_map year_plan assessment providers_page providers parent launcher dns requests_browser activity_browser; do
    echo "Running $suite on $browser"
    LAMP_BROWSER="$browser" python3 "tests/$suite.py"
  done
done

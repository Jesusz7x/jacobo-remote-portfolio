#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."
python -m unittest discover -s tests
node demo/business-sales-dashboard/dashboard.test.js
for asset in studio.js app.js data.js learning.js projects/case.js demo/*/app.js apps/stockpilot/*.js apps/business-sales-dashboard/*.js apps/python-office-tools/*.js; do
    node --check "$asset"
done

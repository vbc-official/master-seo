#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

INPUT_HTML="${1:-${ROOT_DIR}/templates/sample-unoptimized-page.html}"
PROFILE_JSON="${2:-${ROOT_DIR}/templates/sample-site-profile.json}"
OUT_DIR="${3:-${ROOT_DIR}/out-pagespeed-100}"
PYTHON_BIN="${PYTHON_BIN:-python3}"

mkdir -p "${OUT_DIR}"

echo "[1/5] Initial 6/6 Audit (Before)"
"${PYTHON_BIN}" "${SCRIPT_DIR}/seo_geo_pagespeed_6x6_auditor.py" --input "${INPUT_HTML}"

echo ""
echo "[2/5] Auto-Fixing HTML across 6 Pillars"
"${PYTHON_BIN}" "${SCRIPT_DIR}/html_pagespeed_100_autofixer.py" \
  --input "${INPUT_HTML}" \
  --profile "${PROFILE_JSON}" \
  --output "${OUT_DIR}/optimized.html"

echo ""
echo "[3/5] Generating SEO/GEO & Server Config Artifacts"
node "${SCRIPT_DIR}/geo_artifacts_server_config_gen.ts" \
  --profile "${PROFILE_JSON}" \
  --out-dir "${OUT_DIR}"

echo ""
echo "[4/5] Inspecting Core Web Vitals Asset Budgets"
node "${SCRIPT_DIR}/cwv_asset_budget_inspector.js" --dir "${OUT_DIR}"

echo ""
echo "[5/5] Final 6/6 Audit (After)"
"${PYTHON_BIN}" "${SCRIPT_DIR}/seo_geo_pagespeed_6x6_auditor.py" \
  --input "${OUT_DIR}/optimized.html" \
  --check-dir "${OUT_DIR}"

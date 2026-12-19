#!/usr/bin/env node
"use strict";

/**
 * Core Web Vitals Asset Budget Inspector (Zero external dependencies).
 * Checks HTML size, 14KB Critical CSS TCP budget, JS budget, AVIF/WebP adoption,
 * and WOFF2 font usage across a single HTML file or directory.
 */

const fs = require("node:fs");
const path = require("node:path");

const CRITICAL_CSS_BUDGET_BYTES = 14336;
const HTML_RECOMMENDED_BUDGET_BYTES = 102400;
const INLINE_JS_BUDGET_BYTES = 16384;

function parseArgs(argv) {
  let targetDir = null;
  let targetFile = null;
  let asJson = false;

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--dir" && i + 1 < argv.length) {
      targetDir = path.resolve(argv[i + 1]);
      i += 1;
    } else if (arg === "--file" && i + 1 < argv.length) {
      targetFile = path.resolve(argv[i + 1]);
      i += 1;
    } else if (arg === "--json") {
      asJson = true;
    }
  }

  if (!targetDir && !targetFile) {
    console.error(
      "Usage: node scripts/cwv_asset_budget_inspector.js (--dir <dir> | --file <file.html>) [--json]"
    );
    process.exit(2);
  }
  return { targetDir, targetFile, asJson };
}

function collectHtmlFiles(dirPath) {
  const results = [];
  const entries = fs.readdirSync(dirPath, { withFileTypes: true });
  for (const entry of entries) {
    const full = path.join(dirPath, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectHtmlFiles(full));
    } else if (entry.isFile() && /\.html?$/i.test(entry.name)) {
      results.push(full);
    }
  }
  return results;
}

function inspectHtmlFile(filePath) {
  const content = fs.readFileSync(filePath, "utf-8");
  const htmlBytes = Buffer.byteLength(content, "utf-8");

  const styleMatches = [...content.matchAll(/<style\b[^>]*>([\s\S]*?)<\/style>/gi)];
  const inlineCssBytes = styleMatches.reduce(
    (sum, m) => sum + Buffer.byteLength(m[1] || "", "utf-8"),
    0
  );

  const scriptMatches = [...content.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
  let externalJsCount = 0;
  let blockingJsCount = 0;
  let inlineJsBytes = 0;

  for (const m of scriptMatches) {
    const attrs = (m[1] || "").toLowerCase();
    const body = m[2] || "";
    if (attrs.includes("application/ld+json")) {
      continue;
    }
    if (/\bsrc\s*=/.test(attrs)) {
      externalJsCount += 1;
      if (!/\b(defer|async)\b/.test(attrs) && !/type\s*=\s*["']?module/.test(attrs)) {
        blockingJsCount += 1;
      }
    } else {
      inlineJsBytes += Buffer.byteLength(body, "utf-8");
    }
  }

  const imgMatches = [...content.matchAll(/<img\b[^>]*\bsrc\s*=\s*["']([^"']+)["'][^>]*>/gi)];
  const totalImages = imgMatches.length;
  let modernImages = 0;
  for (const m of imgMatches) {
    const src = m[1].split("?")[0].toLowerCase();
    if (src.endsWith(".avif") || src.endsWith(".webp") || src.endsWith(".svg")) {
      modernImages += 1;
    }
  }
  const modernImageRatio = totalImages > 0 ? Math.round((modernImages / totalImages) * 100) : 100;

  const fontUrlMatches = [
    ...content.matchAll(/url\(\s*["']?([^"')]+\.(?:woff2|woff|ttf|otf|eot))["']?\s*\)/gi),
  ];
  const totalFonts = fontUrlMatches.length;
  const woff2Fonts = fontUrlMatches.filter((m) =>
    m[1].toLowerCase().endsWith(".woff2")
  ).length;
  const woff2Ratio = totalFonts > 0 ? Math.round((woff2Fonts / totalFonts) * 100) : 100;

  const budgets = {
    html_within_100kb: htmlBytes <= HTML_RECOMMENDED_BUDGET_BYTES,
    critical_css_within_14kb: inlineCssBytes > 0 && inlineCssBytes <= CRITICAL_CSS_BUDGET_BYTES,
    inline_js_within_16kb: inlineJsBytes <= INLINE_JS_BUDGET_BYTES,
    zero_blocking_js: blockingJsCount === 0,
    modern_image_adoption_100pct: modernImageRatio === 100,
    woff2_or_system_fonts: woff2Ratio === 100,
  };

  const passedBudgets = Object.values(budgets).filter(Boolean).length;
  const totalBudgets = Object.keys(budgets).length;

  return {
    file: filePath,
    metrics: {
      html_bytes: htmlBytes,
      inline_css_bytes: inlineCssBytes,
      inline_css_budget_bytes: CRITICAL_CSS_BUDGET_BYTES,
      external_js_count: externalJsCount,
      blocking_js_count: blockingJsCount,
      inline_js_bytes: inlineJsBytes,
      total_images: totalImages,
      modern_images: modernImages,
      modern_image_pct: modernImageRatio,
      total_font_files: totalFonts,
      woff2_font_files: woff2Fonts,
      woff2_pct: woff2Ratio,
    },
    budgets,
    status: passedBudgets === totalBudgets ? "PASS" : "WARN",
    passed_budgets: passedBudgets,
    total_budgets: totalBudgets,
  };
}

function main() {
  const { targetDir, targetFile, asJson } = parseArgs(process.argv.slice(2));
  const files = targetFile ? [targetFile] : collectHtmlFiles(targetDir);

  if (files.length === 0) {
    console.error("No HTML files found to inspect.");
    process.exit(1);
  }

  const reports = files.map(inspectHtmlFile);
  if (asJson) {
    console.log(JSON.stringify({ inspected: reports.length, reports }, null, 2));
    return;
  }

  console.log("=== CWV Asset Budget Inspector ===");
  for (const r of reports) {
    const m = r.metrics;
    console.log(`\n[${r.status}] ${r.file} (${r.passed_budgets}/${r.total_budgets} budgets passed)`);
    console.log(`  - HTML Size        : ${m.html_bytes} bytes (budget <= ${HTML_RECOMMENDED_BUDGET_BYTES})`);
    console.log(`  - Critical CSS     : ${m.inline_css_bytes} bytes (budget <= ${m.inline_css_budget_bytes})`);
    console.log(`  - JS (ext/block)   : ${m.external_js_count} external, ${m.blocking_js_count} blocking, ${m.inline_js_bytes} inline bytes`);
    console.log(`  - Modern Images    : ${m.modern_images}/${m.total_images} (${m.modern_image_pct}% AVIF/WebP/SVG)`);
    console.log(`  - WOFF2 Fonts      : ${m.woff2_font_files}/${m.total_font_files} (${m.woff2_pct}% WOFF2 or system stack)`);
  }
}

main();

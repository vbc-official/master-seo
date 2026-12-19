# Master SEO (master-seo)

**6/6 SEO & GEO Auditor + Auto-Optimizer for Google PageSpeed 100/100 Full**
**Bộ công cụ kiểm toán & tự động tối ưu SEO, GEO chuẩn 6/6 đạt Google PageSpeed 100/100 Full (0 thư viện ngoài)**

![Zero Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![6/6 Pillars](https://img.shields.io/badge/SEO%20%2B%20GEO-6%2F6%20Pillars-00b0ff)
![PageSpeed Target](https://img.shields.io/badge/PageSpeed-100%2F100-00e676)
![License MIT](https://img.shields.io/badge/license-MIT-blue)

---

## English Overview | Tổng quan Tiếng Việt

**EN:** `master-seo` is a zero-dependency engineering suite built with Python 3.12 stdlib, Node.js v26 native TypeScript/JavaScript stdlib, Bash, and PowerShell 5.1+. It deterministically audits local HTML and live URLs (via Google PageSpeed Insights v5 API), auto-fixes HTML across 6 pillars, generates crawl + AI search + server configuration artifacts (`robots.txt`, `sitemap.xml`, `llms.txt`, `llms-full.txt`, `nginx-pagespeed-100.conf`, `_headers`), and verifies Core Web Vitals asset budgets.

**VI:** `master-seo` là bộ công cụ kỹ thuật không phụ thuộc thư viện ngoài (`pip` = 0, `npm` = 0), giúp kiểm tra và tự động tối ưu toàn diện website đạt chuẩn **6/6 trụ cột SEO & GEO** và **Google PageSpeed 100/100** (Mobile & Desktop). Công cụ hỗ trợ cả kiểm toán offline lẫn gọi trực tiếp Google PageSpeed Insights v5 API, tự động xuất `robots.txt`, `sitemap.xml`, `llms.txt`, `llms-full.txt`, cấu hình Nginx Brotli/HSTS/CSP và kiểm soát ngân sách Critical CSS 14KB.

---

## Architecture | Kiến trúc hệ thống

```text
templates/sample-unoptimized-page.html + sample-site-profile.json
        |
        v
[1] scripts/seo_geo_pagespeed_6x6_auditor.py   --> Offline 6/6 Audit + Live Google PSI v5 API
        |
        v
[2] scripts/html_pagespeed_100_autofixer.py    --> Deterministic 6/6 HTML5 Auto-Optimizer
        |
        v
[3] scripts/geo_artifacts_server_config_gen.ts --> robots.txt, sitemap.xml, llms.txt, llms-full.txt,
        |                                          nginx-pagespeed-100.conf, _headers
        v
[4] scripts/cwv_asset_budget_inspector.js      --> 14KB Critical CSS, JS, AVIF/WebP, WOFF2 Budget Check
        |
        v
[5] Final 6/6 Audit                            --> 6/6 Pillars (100/100 Full)
```

---

## The 6/6 Pillars | 6 Trụ cột chuẩn Google PageSpeed 100/100 & GEO

| # | Pillar (EN) | Trụ cột (VI) | Key Deterministic Checks |
|---|---|---|---|
| 1 | **Performance & Core Web Vitals** | Hiệu năng & CWV | Inline Critical CSS <= 14KB, zero blocking JS/CSS, explicit `width`/`height` (CLS 0), LCP `fetchpriority="high"`, offscreen `loading="lazy"`, `font-display: swap`, Brotli/Gzip + immutable cache |
| 2 | **Accessibility (WCAG 2.2 AA)** | Khả năng truy cập | `<html lang>`, zoomable viewport, skip-link, `<main>` landmark, single `<h1>`, image `alt` text, accessible control names |
| 3 | **Best Practices & Security** | Thực hành tốt & Bảo mật | `<!DOCTYPE html>`, UTF-8, HTTPS-only URLs, `rel="noopener noreferrer"` on `target="_blank"`, zero `document.write`, HSTS/CSP/X-Frame-Options/X-Content-Type-Options/Referrer-Policy |
| 4 | **Technical & On-Page SEO** | SEO Kỹ thuật & On-Page | `<title>` (30-65 chars), `<meta name="description">` (110-165 chars), HTTPS canonical, indexable robots meta, Open Graph + Twitter Card, `robots.txt` + `sitemap.xml` |
| 5 | **Structured Data & Rich Snippets** | Dữ liệu có cấu trúc | Valid `application/ld+json` with `https://schema.org` `@graph`: `Organization`, `WebSite`, `WebPage`/`Article`, `BreadcrumbList`, `FAQPage` |
| 6 | **GEO / AI Search Citation** | Tối ưu trích dẫn AI | Answer-First TL;DR block, visible FAQ section, author + ISO-8601 timestamps, `llms.txt`, `llms-full.txt`, AI crawlers allowed in `robots.txt` |

---

## Quick Start CLI | Hướng dẫn sử dụng nhanh

### 1. Audit an HTML file (Before)
```bash
python scripts/seo_geo_pagespeed_6x6_auditor.py --input templates/sample-unoptimized-page.html
```

### 2. Auto-Fix HTML across all 6 Pillars
```bash
python scripts/html_pagespeed_100_autofixer.py \
  --input templates/sample-unoptimized-page.html \
  --profile templates/sample-site-profile.json \
  --output out-test/optimized.html
```

### 3. Generate SEO, GEO & Server Config Artifacts
```bash
node scripts/geo_artifacts_server_config_gen.ts \
  --profile templates/sample-site-profile.json \
  --out-dir out-test
```

### 4. Re-Audit for 6/6 (100/100 Full) & Check CWV Budgets
```bash
python scripts/seo_geo_pagespeed_6x6_auditor.py --input out-test/optimized.html --check-dir out-test
node scripts/cwv_asset_budget_inspector.js --dir out-test
```

### 5. Live Google PageSpeed Insights v5 Check
```bash
python scripts/seo_geo_pagespeed_6x6_auditor.py --live-psi https://example.vn --strategy both --json
```

### 6. Full Pipeline Wrappers
- **Bash:** `bash scripts/run_pagespeed_100.sh templates/sample-unoptimized-page.html templates/sample-site-profile.json out-test`
- **PowerShell:** `.\scripts\Invoke-SeoGeoPageSpeed100.ps1 -InputHtml .\templates\sample-unoptimized-page.html -ProfileJson .\templates\sample-site-profile.json -OutDir .\out-test`

---

## Before -> After Proof | Kết quả kiểm chứng Trước -> Sau

| Metric / Pillar | Before (`sample-unoptimized-page.html`) | After (`optimized.html` + artifacts) |
|---|---|---|
| Pillar 1: Performance & CWV | 12/100 (FAIL) | **100/100 (PASS)** |
| Pillar 2: Accessibility (WCAG 2.2 AA) | 14/100 (FAIL) | **100/100 (PASS)** |
| Pillar 3: Best Practices & Security | 0/100 (FAIL) | **100/100 (PASS)** |
| Pillar 4: Technical & On-Page SEO | 0/100 (FAIL) | **100/100 (PASS)** |
| Pillar 5: Structured Data & Rich Snippets | 0/100 (FAIL) | **100/100 (PASS)** |
| Pillar 6: GEO / AI Search Citation | 0/100 (FAIL) | **100/100 (PASS)** |
| **Overall Verdict** | **0/6 Pillars (4/100 Average)** | **6/6 Pillars (100/100 Full)** |

---

## License

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).

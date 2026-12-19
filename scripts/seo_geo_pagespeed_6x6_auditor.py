#!/usr/bin/env python3
"""
6/6 SEO & GEO Auditor + Google PageSpeed Insights v5 Client.
Zero external dependencies (Python 3.12 stdlib only).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


REQUIRED_SCHEMA_TYPES = {
    "Organization",
    "WebSite",
    "BreadcrumbList",
    "FAQPage",
}
WEBPAGE_OR_ARTICLE_TYPES = {"WebPage", "Article", "BlogPosting", "TechArticle"}
REQUIRED_SECURITY_HEADERS = [
    "Strict-Transport-Security",
    "Content-Security-Policy",
    "X-Content-Type-Options",
    "X-Frame-Options",
    "Referrer-Policy",
]
AI_BOTS = ["GPTBot", "ClaudeBot", "PerplexityBot"]


@dataclass
class CheckItem:
    id: str
    passed: bool
    message: str


@dataclass
class PillarResult:
    id: str
    name: str
    score: int
    passed_checks: int
    total_checks: int
    checks: list[CheckItem] = field(default_factory=list)


class DocumentInspector(HTMLParser):
    """Deterministic HTML5 inspector using Python stdlib HTMLParser."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str = ""
        self.charset: str = ""
        self.viewport: str = ""
        self.title_parts: list[str] = []
        self.in_title: bool = False
        self.meta_names: dict[str, str] = {}
        self.meta_properties: dict[str, str] = {}
        self.canonical: str = ""
        self.stylesheets: list[dict[str, str]] = []
        self.in_noscript: bool = False
        self.scripts: list[dict[str, Any]] = []
        self.current_script: dict[str, Any] | None = None
        self.styles: list[str] = []
        self.in_style: bool = False
        self.current_style_parts: list[str] = []
        self.images: list[dict[str, str]] = []
        self.links: list[dict[str, Any]] = []
        self.current_link: dict[str, Any] | None = None
        self.buttons: list[dict[str, Any]] = []
        self.current_button: dict[str, Any] | None = None
        self.h1_count: int = 0
        self.has_main: bool = False
        self.main_id: str = ""
        self.has_time_datetime: bool = False
        self.has_geo_tldr: bool = False
        self.has_faq_section: bool = False
        self.mixed_content_urls: list[str] = []

    def _record_mixed(self, url: str) -> None:
        if url.strip().lower().startswith("http://"):
            self.mixed_content_urls.append(url.strip())

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag_l = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        for url_attr in ("href", "src", "action"):
            if url_attr in attr_map:
                self._record_mixed(attr_map[url_attr])

        if tag_l == "html":
            self.html_lang = attr_map.get("lang", "").strip()
        elif tag_l == "title":
            self.in_title = True
        elif tag_l == "meta":
            if "charset" in attr_map:
                self.charset = attr_map["charset"].strip().lower()
            name = attr_map.get("name", "").strip().lower()
            prop = attr_map.get("property", "").strip().lower()
            content = attr_map.get("content", "").strip()
            if name:
                self.meta_names[name] = content
                if name == "viewport":
                    self.viewport = content
            if prop:
                self.meta_properties[prop] = content
        elif tag_l == "noscript":
            self.in_noscript = True
        elif tag_l == "link":
            rel = attr_map.get("rel", "").strip().lower()
            href = attr_map.get("href", "").strip()
            if rel == "canonical" and href:
                self.canonical = href
            if "stylesheet" in rel.split() and not self.in_noscript:
                self.stylesheets.append(attr_map)
        elif tag_l == "style":
            self.in_style = True
            self.current_style_parts = []
        elif tag_l == "script":
            self.current_script = {
                "attrs": attr_map,
                "content_parts": [],
            }
        elif tag_l == "img":
            self.images.append(attr_map)
        elif tag_l == "a":
            self.current_link = {
                "attrs": attr_map,
                "text_parts": [],
            }
        elif tag_l == "button":
            self.current_button = {
                "attrs": attr_map,
                "text_parts": [],
            }
        elif tag_l == "h1":
            self.h1_count += 1
        elif tag_l == "main":
            self.has_main = True
            self.main_id = attr_map.get("id", "").strip()
        elif tag_l == "time":
            if attr_map.get("datetime", "").strip():
                self.has_time_datetime = True
        elif tag_l in ("section", "div", "aside"):
            if attr_map.get("data-geo-tldr", "").lower() == "true":
                self.has_geo_tldr = True
            elem_id = attr_map.get("id", "").lower()
            aria = attr_map.get("aria-label", "").lower()
            if "tldr" in elem_id or "tl;dr" in aria or "summary" in elem_id:
                self.has_geo_tldr = True
            if "faq" in elem_id or "faq" in aria or attr_map.get("data-geo-faq", "").lower() == "true":
                self.has_faq_section = True

    def handle_endtag(self, tag: str) -> None:
        tag_l = tag.lower()
        if tag_l == "title":
            self.in_title = False
        elif tag_l == "noscript":
            self.in_noscript = False
        elif tag_l == "style" and self.in_style:
            self.in_style = False
            self.styles.append("".join(self.current_style_parts))
        elif tag_l == "script" and self.current_script is not None:
            self.current_script["content"] = "".join(self.current_script["content_parts"])
            self.scripts.append(self.current_script)
            self.current_script = None
        elif tag_l == "a" and self.current_link is not None:
            self.current_link["text"] = " ".join("".join(self.current_link["text_parts"]).split())
            self.links.append(self.current_link)
            self.current_link = None
        elif tag_l == "button" and self.current_button is not None:
            self.current_button["text"] = " ".join("".join(self.current_button["text_parts"]).split())
            self.buttons.append(self.current_button)
            self.current_button = None

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self.in_style:
            self.current_style_parts.append(data)
        if self.current_script is not None:
            self.current_script["content_parts"].append(data)
        if self.current_link is not None:
            self.current_link["text_parts"].append(data)
        if self.current_button is not None:
            self.current_button["text_parts"].append(data)


def _score_pillar(pillar_id: str, name: str, checks: list[CheckItem]) -> PillarResult:
    total = len(checks)
    passed = sum(1 for c in checks if c.passed)
    score = round((passed / total) * 100) if total else 0
    return PillarResult(
        id=pillar_id,
        name=name,
        score=score,
        passed_checks=passed,
        total_checks=total,
        checks=checks,
    )


def _read_optional_text(directory: Path | None, filename: str) -> str | None:
    if directory is None:
        return None
    target = directory / filename
    if not target.is_file():
        return None
    return target.read_text(encoding="utf-8", errors="replace")


def audit_html(html_path: Path, check_dir: Path | None = None) -> dict[str, Any]:
    raw_html = html_path.read_text(encoding="utf-8", errors="replace")
    parser = DocumentInspector()
    parser.feed(raw_html)
    parser.close()

    robots_txt = _read_optional_text(check_dir, "robots.txt")
    sitemap_xml = _read_optional_text(check_dir, "sitemap.xml")
    llms_txt = _read_optional_text(check_dir, "llms.txt")
    llms_full_txt = _read_optional_text(check_dir, "llms-full.txt")
    nginx_conf = _read_optional_text(check_dir, "nginx-pagespeed-100.conf")
    headers_file = _read_optional_text(check_dir, "_headers")

    # ------------------------------------------------------------------
    # Pillar 1: Performance & Core Web Vitals
    # ------------------------------------------------------------------
    p1_checks: list[CheckItem] = []

    inline_css_bytes = sum(len(s.encode("utf-8")) for s in parser.styles)
    has_critical_css = inline_css_bytes > 0 and inline_css_bytes <= 14336
    p1_checks.append(
        CheckItem(
            "critical-css-14kb",
            has_critical_css,
            f"Inline critical CSS present and <= 14KB ({inline_css_bytes} bytes)"
            if has_critical_css
            else f"Inline critical CSS missing or exceeds 14KB ({inline_css_bytes} bytes)",
        )
    )

    blocking_scripts = [
        s
        for s in parser.scripts
        if s["attrs"].get("src")
        and "defer" not in s["attrs"]
        and "async" not in s["attrs"]
        and s["attrs"].get("type", "").lower() != "module"
    ]
    p1_checks.append(
        CheckItem(
            "no-blocking-js",
            len(blocking_scripts) == 0,
            "All external scripts use defer, async, or type=module"
            if not blocking_scripts
            else f"Found {len(blocking_scripts)} render-blocking external script(s)",
        )
    )

    blocking_css = [
        css
        for css in parser.stylesheets
        if css.get("media", "").lower() != "print"
    ]
    p1_checks.append(
        CheckItem(
            "no-blocking-css",
            len(blocking_css) == 0,
            "No render-blocking external stylesheets"
            if not blocking_css
            else f"Found {len(blocking_css)} render-blocking stylesheet(s)",
        )
    )

    imgs = parser.images
    imgs_with_dims = [
        img
        for img in imgs
        if img.get("width", "").isdigit() and img.get("height", "").isdigit()
    ]
    dims_ok = len(imgs) > 0 and len(imgs_with_dims) == len(imgs)
    p1_checks.append(
        CheckItem(
            "image-dimensions-cls",
            dims_ok,
            f"All {len(imgs)} image(s) define explicit width and height (CLS safe)"
            if dims_ok
            else f"{len(imgs) - len(imgs_with_dims)} of {len(imgs)} image(s) missing integer width/height",
        )
    )

    lcp_hero_ok = False
    offscreen_lazy_ok = False
    if imgs:
        first_img = imgs[0]
        lcp_hero_ok = (
            first_img.get("fetchpriority", "").lower() == "high"
            and first_img.get("loading", "").lower() != "lazy"
        )
        if len(imgs) == 1:
            offscreen_lazy_ok = True
        else:
            offscreen_lazy_ok = all(
                img.get("loading", "").lower() == "lazy" for img in imgs[1:]
            )
    p1_checks.append(
        CheckItem(
            "lcp-hero-fetchpriority",
            lcp_hero_ok,
            "Primary hero image sets fetchpriority=high without loading=lazy"
            if lcp_hero_ok
            else "Primary hero image missing fetchpriority=high or erroneously lazy-loaded",
        )
    )
    p1_checks.append(
        CheckItem(
            "offscreen-images-lazy",
            offscreen_lazy_ok,
            "All below-the-fold images use loading=lazy"
            if offscreen_lazy_ok
            else "Below-the-fold images missing loading=lazy",
        )
    )

    all_css = "\n".join(parser.styles)
    if "@font-face" in all_css.lower():
        font_display_ok = bool(re.search(r"font-display\s*:\s*(swap|optional)", all_css, re.I))
    else:
        font_display_ok = True
    p1_checks.append(
        CheckItem(
            "font-display-swap",
            font_display_ok,
            "Font loading uses font-display: swap/optional (or system font stack)"
            if font_display_ok
            else "@font-face missing font-display: swap",
        )
    )

    server_perf_ok = bool(
        nginx_conf
        and ("brotli" in nginx_conf.lower() or "gzip on" in nginx_conf.lower())
        and "immutable" in nginx_conf.lower()
        and headers_file
        and "immutable" in headers_file.lower()
    )
    p1_checks.append(
        CheckItem(
            "server-compression-caching",
            server_perf_ok,
            "nginx-pagespeed-100.conf and _headers configure compression + immutable caching"
            if server_perf_ok
            else "Missing compression or immutable caching config in nginx-pagespeed-100.conf / _headers",
        )
    )

    pillar_1 = _score_pillar("performance-cwv", "Performance & Core Web Vitals", p1_checks)

    # ------------------------------------------------------------------
    # Pillar 2: Accessibility (WCAG 2.2 AA)
    # ------------------------------------------------------------------
    p2_checks: list[CheckItem] = []

    p2_checks.append(
        CheckItem(
            "html-lang",
            bool(parser.html_lang),
            f"Root <html lang=\"{parser.html_lang}\"> is declared"
            if parser.html_lang
            else "Missing lang attribute on <html>",
        )
    )

    vp_lower = parser.viewport.lower()
    vp_zoomable = (
        bool(vp_lower)
        and "user-scalable=no" not in vp_lower
        and "user-scalable=0" not in vp_lower
        and not re.search(r"maximum-scale\s*=\s*1(\.0)?(\D|$)", vp_lower)
    )
    p2_checks.append(
        CheckItem(
            "viewport-zoomable",
            vp_zoomable,
            "Viewport meta allows user pinch-zoom"
            if vp_zoomable
            else "Viewport missing or disables zoom (user-scalable=no / maximum-scale=1)",
        )
    )

    has_skip_link = any(
        link["attrs"].get("href", "").startswith("#")
        and (
            "skip" in link["text"].lower()
            or "skip" in link["attrs"].get("class", "").lower()
            or (parser.main_id and link["attrs"].get("href") == f"#{parser.main_id}")
        )
        for link in parser.links
    )
    p2_checks.append(
        CheckItem(
            "skip-link",
            has_skip_link,
            "Keyboard skip-to-main-content link present"
            if has_skip_link
            else "Missing skip-to-main-content anchor link",
        )
    )

    p2_checks.append(
        CheckItem(
            "main-landmark",
            parser.has_main,
            "<main> landmark present" if parser.has_main else "Missing <main> landmark",
        )
    )

    p2_checks.append(
        CheckItem(
            "single-h1",
            parser.h1_count == 1,
            "Exactly one <h1> heading present"
            if parser.h1_count == 1
            else f"Expected 1 <h1>, found {parser.h1_count}",
        )
    )

    imgs_alt_ok = len(imgs) > 0 and all(
        bool(img.get("alt", "").strip()) or img.get("aria-hidden", "").lower() == "true"
        for img in imgs
    )
    p2_checks.append(
        CheckItem(
            "image-alt-text",
            imgs_alt_ok,
            "All images have descriptive alt text"
            if imgs_alt_ok
            else "One or more images missing alt text",
        )
    )

    controls = parser.links + parser.buttons
    controls_ok = all(
        bool(c["text"].strip()) or bool(c["attrs"].get("aria-label", "").strip())
        for c in controls
    )
    p2_checks.append(
        CheckItem(
            "accessible-control-names",
            controls_ok,
            "All links and buttons have discernible accessible names"
            if controls_ok
            else "One or more links/buttons lack text or aria-label",
        )
    )

    pillar_2 = _score_pillar("accessibility-wcag", "Accessibility (WCAG 2.2 AA)", p2_checks)

    # ------------------------------------------------------------------
    # Pillar 3: Best Practices & Security
    # ------------------------------------------------------------------
    p3_checks: list[CheckItem] = []

    has_doctype = raw_html.lstrip().lower().startswith("<!doctype html>")
    p3_checks.append(
        CheckItem(
            "html5-doctype",
            has_doctype,
            "Valid HTML5 <!DOCTYPE html> declaration"
            if has_doctype
            else "Missing <!DOCTYPE html>",
        )
    )

    p3_checks.append(
        CheckItem(
            "utf8-charset",
            parser.charset == "utf-8",
            "<meta charset=\"utf-8\"> declared"
            if parser.charset == "utf-8"
            else "Missing <meta charset=\"utf-8\">",
        )
    )

    p3_checks.append(
        CheckItem(
            "https-no-mixed-content",
            len(parser.mixed_content_urls) == 0,
            "Zero http:// mixed-content URLs"
            if not parser.mixed_content_urls
            else f"Found {len(parser.mixed_content_urls)} insecure http:// URL(s)",
        )
    )

    unsafe_blank_links = [
        link
        for link in parser.links
        if link["attrs"].get("target", "").lower() == "_blank"
        and not (
            "noopener" in link["attrs"].get("rel", "").lower().split()
            and "noreferrer" in link["attrs"].get("rel", "").lower().split()
        )
    ]
    p3_checks.append(
        CheckItem(
            "safe-target-blank",
            len(unsafe_blank_links) == 0,
            "All target=_blank links include rel=\"noopener noreferrer\""
            if not unsafe_blank_links
            else f"Found {len(unsafe_blank_links)} target=_blank link(s) missing rel=\"noopener noreferrer\"",
        )
    )

    has_doc_write = any("document.write" in s.get("content", "") for s in parser.scripts)
    p3_checks.append(
        CheckItem(
            "no-document-write",
            not has_doc_write,
            "No document.write() calls found"
            if not has_doc_write
            else "Deprecated document.write() detected",
        )
    )

    sec_headers_ok = False
    if nginx_conf and headers_file:
        sec_headers_ok = all(
            (h.lower() in nginx_conf.lower() and h.lower() in headers_file.lower())
            for h in REQUIRED_SECURITY_HEADERS
        )
    p3_checks.append(
        CheckItem(
            "security-headers-config",
            sec_headers_ok,
            "All required security headers configured in nginx-pagespeed-100.conf and _headers"
            if sec_headers_ok
            else "Missing security headers in nginx-pagespeed-100.conf / _headers",
        )
    )

    pillar_3 = _score_pillar("best-practices-security", "Best Practices & Security", p3_checks)

    # ------------------------------------------------------------------
    # Pillar 4: Technical & On-Page SEO
    # ------------------------------------------------------------------
    p4_checks: list[CheckItem] = []

    title_text = " ".join("".join(parser.title_parts).split())
    title_ok = 30 <= len(title_text) <= 65
    p4_checks.append(
        CheckItem(
            "title-length",
            title_ok,
            f"<title> length optimal ({len(title_text)} chars)"
            if title_ok
            else f"<title> length out of 30-65 range ({len(title_text)} chars)",
        )
    )

    desc_text = parser.meta_names.get("description", "")
    desc_ok = 110 <= len(desc_text) <= 165
    p4_checks.append(
        CheckItem(
            "meta-description-length",
            desc_ok,
            f"Meta description length optimal ({len(desc_text)} chars)"
            if desc_ok
            else f"Meta description length out of 110-165 range ({len(desc_text)} chars)",
        )
    )

    canonical_ok = parser.canonical.startswith("https://")
    p4_checks.append(
        CheckItem(
            "canonical-url",
            canonical_ok,
            f"HTTPS canonical URL set ({parser.canonical})"
            if canonical_ok
            else "Missing HTTPS <link rel=\"canonical\">",
        )
    )

    robots_meta = parser.meta_names.get("robots", "").lower()
    robots_meta_ok = "index" in robots_meta and "follow" in robots_meta and "noindex" not in robots_meta
    p4_checks.append(
        CheckItem(
            "robots-meta",
            robots_meta_ok,
            f"Indexable robots meta present ({robots_meta})"
            if robots_meta_ok
            else "Missing or non-indexable <meta name=\"robots\">",
        )
    )

    og_required = ["og:title", "og:description", "og:type", "og:url", "og:image"]
    og_ok = all(bool(parser.meta_properties.get(k)) for k in og_required)
    p4_checks.append(
        CheckItem(
            "open-graph-tags",
            og_ok,
            "Complete Open Graph tags present"
            if og_ok
            else "Missing required Open Graph tags (og:title/description/type/url/image)",
        )
    )

    tw_required = ["twitter:card", "twitter:title", "twitter:description", "twitter:image"]
    tw_ok = all(
        bool(parser.meta_names.get(k) or parser.meta_properties.get(k))
        for k in tw_required
    )
    p4_checks.append(
        CheckItem(
            "twitter-card-tags",
            tw_ok,
            "Complete Twitter Card tags present"
            if tw_ok
            else "Missing required Twitter Card tags",
        )
    )

    crawl_artifacts_ok = bool(
        robots_txt
        and "sitemap:" in robots_txt.lower()
        and sitemap_xml
        and "<urlset" in sitemap_xml.lower()
        and "<loc>https://" in sitemap_xml.lower()
    )
    p4_checks.append(
        CheckItem(
            "robots-and-sitemap",
            crawl_artifacts_ok,
            "robots.txt and sitemap.xml present and valid"
            if crawl_artifacts_ok
            else "Missing or invalid robots.txt / sitemap.xml in check directory",
        )
    )

    pillar_4 = _score_pillar("technical-onpage-seo", "Technical & On-Page SEO", p4_checks)

    # ------------------------------------------------------------------
    # Pillar 5: Structured Data & Rich Snippets
    # ------------------------------------------------------------------
    p5_checks: list[CheckItem] = []

    ld_scripts = [
        s for s in parser.scripts
        if s["attrs"].get("type", "").strip().lower() == "application/ld+json"
    ]
    parsed_graphs: list[dict[str, Any]] = []
    valid_json_ld = False
    has_schema_context = False
    found_types: set[str] = set()

    for script in ld_scripts:
        try:
            payload = json.loads(script.get("content", ""))
            valid_json_ld = True
            ctx = str(payload.get("@context", ""))
            if "schema.org" in ctx:
                has_schema_context = True
            graph = payload.get("@graph")
            if isinstance(graph, list):
                for node in graph:
                    if isinstance(node, dict):
                        parsed_graphs.append(node)
                        t = node.get("@type")
                        if isinstance(t, str):
                            found_types.add(t)
                        elif isinstance(t, list):
                            found_types.update(str(x) for x in t)
            elif isinstance(payload, dict) and "@type" in payload:
                t = payload.get("@type")
                if isinstance(t, str):
                    found_types.add(t)
        except json.JSONDecodeError:
            valid_json_ld = False

    p5_checks.append(
        CheckItem(
            "valid-json-ld",
            valid_json_ld and has_schema_context,
            "Valid application/ld+json with https://schema.org @context"
            if (valid_json_ld and has_schema_context)
            else "Missing or invalid Schema.org JSON-LD script",
        )
    )

    for req_type in ("Organization", "WebSite", "BreadcrumbList", "FAQPage"):
        ok = req_type in found_types
        p5_checks.append(
            CheckItem(
                f"schema-{req_type.lower()}",
                ok,
                f"Schema.org {req_type} entity present"
                if ok
                else f"Missing Schema.org {req_type} in @graph",
            )
        )

    has_page_entity = bool(found_types & WEBPAGE_OR_ARTICLE_TYPES)
    p5_checks.append(
        CheckItem(
            "schema-webpage-or-article",
            has_page_entity,
            "Schema.org WebPage/Article entity present"
            if has_page_entity
            else "Missing Schema.org WebPage or Article in @graph",
        )
    )

    pillar_5 = _score_pillar("structured-data-schema", "Structured Data & Rich Snippets", p5_checks)

    # ------------------------------------------------------------------
    # Pillar 6: GEO / AI Search Citation Readiness
    # ------------------------------------------------------------------
    p6_checks: list[CheckItem] = []

    p6_checks.append(
        CheckItem(
            "geo-answer-first-tldr",
            parser.has_geo_tldr,
            "Answer-First TL;DR summary section present"
            if parser.has_geo_tldr
            else "Missing Answer-First TL;DR block (data-geo-tldr=\"true\")",
        )
    )

    p6_checks.append(
        CheckItem(
            "geo-visible-faq",
            parser.has_faq_section,
            "Visible FAQ / structured Q&A section present"
            if parser.has_faq_section
            else "Missing visible FAQ section matching structured data",
        )
    )

    author_ok = bool(parser.meta_names.get("author"))
    freshness_ok = parser.has_time_datetime and bool(
        parser.meta_properties.get("article:modified_time")
    )
    p6_checks.append(
        CheckItem(
            "geo-author-freshness",
            author_ok and freshness_ok,
            "Author metadata and ISO-8601 publication/modification timestamps present"
            if (author_ok and freshness_ok)
            else "Missing author meta, article:modified_time, or <time datetime>",
        )
    )

    llms_ok = bool(llms_txt and llms_txt.lstrip().startswith("# ") and "llms-full.txt" in llms_txt)
    p6_checks.append(
        CheckItem(
            "geo-llms-txt",
            llms_ok,
            "Valid llms.txt index present"
            if llms_ok
            else "Missing or incomplete llms.txt in check directory",
        )
    )

    llms_full_ok = bool(llms_full_txt and llms_full_txt.lstrip().startswith("# ") and len(llms_full_txt) > 200)
    p6_checks.append(
        CheckItem(
            "geo-llms-full-txt",
            llms_full_ok,
            "Valid llms-full.txt knowledge file present"
            if llms_full_ok
            else "Missing or incomplete llms-full.txt in check directory",
        )
    )

    ai_bots_ok = False
    if robots_txt:
        ai_bots_ok = all(
            re.search(rf"User-agent:\s*{bot}\s+Allow:\s*/", robots_txt, re.I) is not None
            for bot in AI_BOTS
        )
    p6_checks.append(
        CheckItem(
            "geo-ai-crawlers-allowed",
            ai_bots_ok,
            "AI search crawlers (GPTBot, ClaudeBot, PerplexityBot) explicitly allowed in robots.txt"
            if ai_bots_ok
            else "AI crawlers not explicitly allowed in robots.txt",
        )
    )

    pillar_6 = _score_pillar("geo-ai-citation", "GEO / AI Search Citation Readiness", p6_checks)

    pillars = [pillar_1, pillar_2, pillar_3, pillar_4, pillar_5, pillar_6]
    perfect_pillars = sum(1 for p in pillars if p.score == 100)
    overall_score = round(sum(p.score for p in pillars) / len(pillars))
    verdict = (
        "6/6 Pillars (100/100 Full)"
        if perfect_pillars == 6
        else f"{perfect_pillars}/6 Pillars ({overall_score}/100 Average)"
    )

    return {
        "input_file": str(html_path),
        "check_dir": str(check_dir) if check_dir else None,
        "perfect_pillars": perfect_pillars,
        "total_pillars": 6,
        "overall_score": overall_score,
        "verdict": verdict,
        "pillars": [
            {
                "id": p.id,
                "name": p.name,
                "score": p.score,
                "passed_checks": p.passed_checks,
                "total_checks": p.total_checks,
                "checks": [
                    {"id": c.id, "passed": c.passed, "message": c.message}
                    for c in p.checks
                ],
            }
            for p in pillars
        ],
    }


def fetch_live_psi(url: str, strategy: str = "mobile", api_key: str | None = None) -> dict[str, Any]:
    """Query Google PageSpeed Insights v5 API using stdlib urllib."""
    strategies = ["mobile", "desktop"] if strategy == "both" else [strategy]
    results: dict[str, Any] = {"url": url, "strategies": {}}
    categories = ["performance", "accessibility", "best-practices", "seo"]

    for strat in strategies:
        params: list[tuple[str, str]] = [("url", url), ("strategy", strat)]
        for cat in categories:
            params.append(("category", cat))
        if api_key:
            params.append(("key", api_key))
        endpoint = (
            "https://www.googleapis.com/pagespeedonline/v5/runPagespeed?"
            + urllib.parse.urlencode(params)
        )
        req = urllib.request.Request(
            endpoint,
            headers={"User-Agent": "master-seo/1.0"},
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            results["strategies"][strat] = {"error": f"HTTP {exc.code}: {body[:300]}"}
            continue
        except urllib.error.URLError as exc:
            results["strategies"][strat] = {"error": f"Network error: {exc.reason}"}
            continue

        lh = data.get("lighthouseResult", {})
        cats = lh.get("categories", {})
        audits = lh.get("audits", {})
        scores = {
            k: round((v.get("score") or 0) * 100)
            for k, v in cats.items()
        }
        cwv = {
            "LCP": audits.get("largest-contentful-paint", {}).get("displayValue", "n/a"),
            "TBT": audits.get("total-blocking-time", {}).get("displayValue", "n/a"),
            "CLS": audits.get("cumulative-layout-shift", {}).get("displayValue", "n/a"),
            "FCP": audits.get("first-contentful-paint", {}).get("displayValue", "n/a"),
            "SI": audits.get("speed-index", {}).get("displayValue", "n/a"),
        }
        results["strategies"][strat] = {
            "scores": scores,
            "core_web_vitals": cwv,
        }
    return results


def format_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# SEO & GEO PageSpeed 100 - 6/6 Audit Report",
        "",
        f"- **Target:** `{report['input_file']}`",
        f"- **Artifacts Dir:** `{report['check_dir'] or 'None'}`",
        f"- **Verdict:** **{report['verdict']}**",
        "",
        "| # | Pillar | Score | Passed | Status |",
        "|---|--------|------:|-------:|--------|",
    ]
    for idx, p in enumerate(report["pillars"], 1):
        status = "PASS (100)" if p["score"] == 100 else "FAIL"
        lines.append(
            f"| {idx} | {p['name']} | {p['score']}/100 | {p['passed_checks']}/{p['total_checks']} | {status} |"
        )
    lines.append("")
    for p in report["pillars"]:
        failed = [c for c in p["checks"] if not c["passed"]]
        if failed:
            lines.append(f"## Fixes Needed: {p['name']}")
            for c in failed:
                lines.append(f"- `{c['id']}`: {c['message']}")
            lines.append("")
    return "\n".join(lines)


def format_text(report: dict[str, Any]) -> str:
    lines = [
        f"=== SEO & GEO PageSpeed 100 Audit ===",
        f"Target       : {report['input_file']}",
        f"Artifacts Dir: {report['check_dir'] or '(none)'}",
        f"Verdict      : {report['verdict']}",
        "",
    ]
    for idx, p in enumerate(report["pillars"], 1):
        tag = "PASS" if p["score"] == 100 else "FAIL"
        lines.append(
            f"[{tag}] Pillar {idx}: {p['name']} -> {p['score']}/100 ({p['passed_checks']}/{p['total_checks']} checks)"
        )
        for c in p["checks"]:
            if not c["passed"]:
                lines.append(f"       - FAIL [{c['id']}]: {c['message']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="6/6 SEO & GEO Auditor + Google PageSpeed Insights v5 Client"
    )
    ap.add_argument("--input", type=Path, help="Path to local HTML file to audit")
    ap.add_argument(
        "--check-dir",
        type=Path,
        default=None,
        help="Optional directory containing robots.txt, sitemap.xml, llms.txt, llms-full.txt, nginx-pagespeed-100.conf, _headers",
    )
    ap.add_argument("--live-psi", type=str, help="Live URL to test via Google PageSpeed Insights v5 API")
    ap.add_argument(
        "--strategy",
        choices=["mobile", "desktop", "both"],
        default="mobile",
        help="PSI strategy (default: mobile)",
    )
    ap.add_argument(
        "--api-key",
        type=str,
        default=os.environ.get("PSI_API_KEY"),
        help="Optional Google PSI API key (or set PSI_API_KEY env var)",
    )
    ap.add_argument("--json", action="store_true", help="Output JSON")
    ap.add_argument("--markdown", action="store_true", help="Output Markdown")
    args = ap.parse_args(argv)

    if not args.input and not args.live_psi:
        ap.error("Provide --input <html_file> and/or --live-psi <url>")

    combined: dict[str, Any] = {}
    if args.input:
        if not args.input.is_file():
            print(f"Error: HTML file not found: {args.input}", file=sys.stderr)
            return 2
        combined["offline_audit"] = audit_html(args.input, args.check_dir)

    if args.live_psi:
        combined["live_psi"] = fetch_live_psi(args.live_psi, args.strategy, args.api_key)

    if args.json:
        payload = combined["offline_audit"] if (len(combined) == 1 and "offline_audit" in combined) else combined
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    elif args.markdown and "offline_audit" in combined:
        print(format_markdown(combined["offline_audit"]))
        if "live_psi" in combined:
            print("\n## Live Google PageSpeed Insights v5\n")
            print("```json")
            print(json.dumps(combined["live_psi"], indent=2, ensure_ascii=False))
            print("```")
    else:
        if "offline_audit" in combined:
            print(format_text(combined["offline_audit"]))
        if "live_psi" in combined:
            print("\n=== Live Google PageSpeed Insights v5 ===")
            print(json.dumps(combined["live_psi"], indent=2, ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

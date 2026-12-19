# GEO / AI Search Citation Optimization Guide

Generative Engine Optimization (GEO) ensures your web pages are accurately retrieved, parsed, and cited by Google AI Overviews, ChatGPT Search, Perplexity, and Claude.

## 1. Answer-First Architecture

AI retrieval pipelines chunk HTML documents into small passages. Pages that bury conclusions under marketing fluff lose citations.

- Place a dedicated `<section aria-label="TL;DR Summary" data-geo-tldr="true">` immediately after the primary `<h1>`.
- Write 40 to 70 words in neutral, factual prose containing the core entity name, primary capability, and measurable outcomes.
- Follow with a concise `<ul>` of verifiable facts (numbers, SLAs, standards, dates).

## 2. Dual-Layer Structured Data (HTML + JSON-LD)

AI systems cross-check visible HTML against structured JSON-LD to verify factual consistency:

- Every FAQ item in `FAQPage` JSON-LD must appear verbatim in visible HTML inside `<section id="faq">`.
- Author names, `datePublished`, and `dateModified` in `WebPage`/`Article` JSON-LD must match `<meta name="author">`, `<meta property="article:modified_time">`, and `<time datetime="...">`.
- Use stable `@id` URIs (e.g., `https://example.vn/#organization`, `https://example.vn/#website`) to link entities cleanly.

## 3. Standard `llms.txt` and `llms-full.txt`

The `llms.txt` specification provides a Markdown-first index for LLM agents and search crawlers:

- **`/llms.txt`:** Starts with `# <Site Name>`, a one-line blockquote summary (`> ...`), key facts, and categorized links to canonical pages and `/llms-full.txt`.
- **`/llms-full.txt`:** Contains the full plain-Markdown knowledge payload (overview, technical specifications, key facts, and complete FAQ Q&A) so an LLM can ingest authoritative brand knowledge in one request with zero HTML boilerplate.

## 4. Crawler Directives in `robots.txt`

To be cited by modern AI answer engines, verify that `robots.txt` does not accidentally block search-oriented AI bots:

```text
User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Google-Extended
Allow: /
```

## 5. Performance Synergy

Fast pages (TTFB < 200ms, LCP < 1.2s, clean server-rendered HTML without heavy client-side JS hydration) are crawled more deeply and reliably by both Googlebot and AI retrieval bots, which often impose strict fetch timeouts and skip heavy JavaScript execution.

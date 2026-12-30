# General Universal Research Pack (`packs/general-universal/`)

Exhaustive, domain-neutral investigative research pack backed exclusively by permissive-OSI search, extraction, archival, and document-intelligence tools (Planes `R2a`–`R2d`).

## Verified Permissive-OSI Tool Stack

- **Compliant Search MCPs (Disjoint `owns_sources`):**
  - `brave/brave-search-mcp-server` (`MIT`, `v2.2.0`) — independent non-Google web, news, and local discovery (`BRAVE_API_KEY`).
  - `exa-labs/exa-mcp-server` (`MIT`, `v3.7.0`) — neural/semantic web, docs, and regulatory notice search (`EXA_API_KEY`).
  - `tavily-ai/tavily-mcp` (`MIT`, `v0.2.23`) — research-tuned search and clean extraction (`TAVILY_API_KEY`).
  - `parallel-web/search-mcp` (`MIT`, `v0.1.3`) — optional zero-key starter search & long-excerpt fetch.
  - `docling-project/docling-mcp` (`MIT`, `3.5.1`) — deep-layout PDF/Office/table extraction with page/bbox provenance (**bare ONLY — `[smolagents]` banned**).
- **Compliant Extraction & Archival (`connectors/` adapter):**
  - `scrapy/protego` (`BSD-3-Clause`, `0.7.0`) — mandatory RFC 9309 `robots.txt` & `Crawl-delay` pre-fetch gate.
  - `adbar/trafilatura` (`Apache-2.0`, `2.4.0`) — zero-stealth HTML-to-Markdown/text & metadata extraction.
  - `webrecorder/warcio` (`Apache-2.0`, `1.8.2`) — byte-exact ISO 28500 `.warc.gz` + SHA-256 provenance archive.
  - `docling-project/docling` (`MIT`, `2.159.2`) — structured PDF/Office parsing with Apache-2.0 Granite Docling V2.

## Excluded Tools (Hard Firewall)

- **Zero stealth/impersonation:** `crawlee`/`impit`/`browserforge`, `crawl4ai`, `patchright`, `playwright-stealth`, `scrapling`, `curl_cffi`, `cloudscraper`, `2captcha`/`capsolver`.
- **Zero AGPL-3.0 in core:** `searxng` and `firecrawl` are strictly excluded from core dependencies.

## Decision Lens

Uses `custom_rubric_v1` with mandatory `>= 25%` disconfirmation query ratio, `origin_root_id` syndication collapse, zero Tier-3-only critical claims, and explicit steelmanned `contradictions.json`.

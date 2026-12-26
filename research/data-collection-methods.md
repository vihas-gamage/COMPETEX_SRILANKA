# Data Collection Methods — COMPETEX Sri Lanka

Last updated: 2026-12-11

This document evaluates every competition information collection channel in Sri Lanka across **technical feasibility**, **legal & ethical permissibility** (including Sri Lanka's **Personal Data Protection Act No. 9 of 2022 [PDPA]**, copyright law, and platform Terms of Service), and **operational risk**.

---

## 1. RSS / Atom Feeds (`rss`)

- **Technical feasibility:** High. WordPress-based university faculties, IEEE chapters (e.g., `ieee.lk`), and professional associations frequently expose `/feed/` or `<link rel="alternate" type="application/rss+xml">`. Payloads are lightweight XML with publication dates, titles, links, and excerpts.
- **Legal & ethical status:** Permitted by design. RSS feeds are intentionally published for syndication and automated polling.
- **Compliance controls:**
  - Identify with `CompetexBot/1.0 (+https://competex.lk/about)`.
  - Use conditional HTTP requests (`ETag`, `If-Modified-Since`).
  - Store factual metadata + short original summary + canonical source URL; never republish full copyrighted article bodies.
- **Risks & mitigations:** Low risk. Some Sri Lankan university WordPress feeds include non-competition news (exam notices, tender calls). Mitigate with Stage 4 relevance filtering (keyword pre-filter + LLM classifier).

---

## 2. XML Sitemaps (`sitemap`)

- **Technical feasibility:** Medium–High. Many `.lk` institutional and dedicated event portals publish `/sitemap.xml` or `/sitemap_index.xml` referenced in `robots.txt`. Useful for discovering new `/events/`, `/news/`, or `/competitions/` URLs with `<lastmod>` timestamps.
- **Legal & ethical status:** Permitted when `robots.txt` allows crawling of the target path.
- **Compliance controls:** Parse `robots.txt` per host (cached 24h), honor `Crawl-delay`, enforce minimum 3-second per-host throttle, and apply SSRF validation to all URLs before fetching.
- **Risks & mitigations:** Sitemaps can be huge on major university sites. Restrict discovery to allow-listed path prefixes (e.g., `/news/`, `/events/`, `/notices/`, `/competitions/`).

---

## 3. Public HTML Listing Pages (`html`)

- **Technical feasibility:** High for static/server-rendered sites; Medium for JS-heavy SPAs (some hackathon microsites built in React/Next.js).
- **Legal & ethical status:** Permitted on publicly accessible pages where `robots.txt` allows `CompetexBot/1.0` and ToS does not forbid non-commercial/indexing bots.
- **Compliance controls:**
  - Never crawl behind login walls, paywalls, or CAPTCHAs.
  - Respect HTTP `429` / `503` with exponential backoff and `Retry-After`.
  - Store normalized text snapshots internally with content hashes for change detection and provenance verification; never serve full third-party text publicly.
  - Do not copy third-party logos or artwork without official permission or organiser upload (render deterministic SVG monograms/art instead).
- **Risks & mitigations:**
  - **Layout drift:** Sri Lankan hackathon microsites often change structure every year or move to a new subdomain/domain. Mitigate via LLM structured extraction with strict evidence-span validation rather than brittle CSS selectors.
  - **SSL/TLS & downtime:** Government `.gov.lk` and university `.ac.lk` servers occasionally experience expired certificates or intermittent downtime. Track via source health scores and exponential backoff without crashing the worker.

---

## 4. Permitted Public & Search APIs (`api`)

- **Technical feasibility:** High when API keys are configured (Brave Search API, Google Programmable Search Engine, Bing Web Search API, Eventbrite/Devpost/Kaggle public APIs).
- **Legal & ethical status:** Fully permitted under each API provider's developer terms and rate limits.
- **Compliance controls:** Keep API keys exclusively in environment variables; ship disabled adapters until credentials are configured; query in English, Sinhala (`තරඟාවලිය`, `හැකැටෝන්`, `ඔලිම්පියාඩ්`), and Tamil (`போட்டி`, `ஹேக்கத்தான்`).
- **Risks & mitigations:** Quota costs and noisy results (e.g., job exams or commercial promotions). Mitigate with strict query templates, domain allow/deny lists, and budget caps per daily run.

---

## 5. Social Media & Poster Announcements (`social_manual`)

- **Technical reality in Sri Lanka:** A large share of Sri Lankan university hackathons, inter-school debates, photography contests, and esports tournaments are announced *first*—and sometimes *exclusively*—as graphic posters on **Facebook, Instagram, LinkedIn, and WhatsApp channels**.
- **Legal & ethical status:**
  - **Automated scraping of Facebook, Instagram, and LinkedIn is STRICTLY PROHIBITED** by their Terms of Service, requires authentication, and triggers anti-bot defenses. COMPETEX MUST NOT scrape these platforms.
  - **Permitted paths:**
    1. Official Graph/Pages API integrations only after explicit app review and page-owner consent (P2).
    2. **Community Link & Poster Submission (P0):** Any student or user can paste a public announcement URL or upload a competition poster image. The system runs OCR / Vision extraction with evidence verification and routes the draft to the human review queue (`community_submitted`).
    3. **Direct Organiser Portal (P0):** Verified clubs, IEEE branches, schools, and companies submit and update their own competitions directly.
- **Risks & mitigations:** Posters often omit the year, exact closing time, or eligibility details, or get reposted with outdated dates. Mitigate by requiring human review before publication and enforcing `deadline_precision` (`day` / `month` / `unknown`) rather than guessing.

---

## 6. Direct Organiser Submissions (`submission`)

- **Technical feasibility:** Highest data accuracy and lowest maintenance cost.
- **Legal & ethical status:** Explicit consent and licensing granted at submission time under COMPETEX Organiser Terms.
- **Compliance controls:**
  - New organiser accounts are **unverified by default**; verification requires admin review with domain email proof or official institutional link.
  - Uploaded banners and PDF guidelines undergo MIME sniffing, extension allow-listing, size limits (≤5 MB image, ≤10 MB PDF), and sanitized filenames.

---

## 7. Security & Privacy (Sri Lanka PDPA No. 9 of 2022)

- **SSRF Defense:** Every user-submitted URL and redirected URL is resolved and checked against loopback (`127.0.0.0/8`, `::1`), RFC1918 private ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`), link-local/cloud metadata (`169.254.0.0/16`, `fe80::/10`), and non-HTTP(S) schemes before any socket connects.
- **PDPA Compliance:**
  - Collect only public competition facts and institutional contact details published intentionally for applicants.
  - Do not harvest personal phone numbers or private email addresses of students from announcements without masking/review.
  - For COMPETEX user accounts, minimize personal data (education level, interests, district are optional), state purpose clearly at onboarding, provide one-click email unsubscribe, and support full account + data deletion.

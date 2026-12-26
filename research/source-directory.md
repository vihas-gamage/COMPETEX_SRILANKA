# Sri Lankan Competition Source Directory Summary

Generated from live HTTP + `robots.txt` probe on **2026-12-11 UTC** (`CompetexBot/1.0 (+https://competex.lk/about)`).
Full structured dataset: [`source-directory.csv`](./source-directory.csv).

## Verification Breakdown

| Metric | Count | Notes |
|---|---:|---|
| Total candidate sources investigated | **70** | State universities, non-state HEIs, student societies, IEEE/tech bodies, ministries, olympiads, startups, creative & esports |
| **Verified** (HTTP 200–399 fetched live) | **61** | Accessible public pages confirmed in this session |
| **Inaccessible** (error / blocked / DNS / SSL) | **9** | Honestly marked `inaccessible` with exact error codes |
| **Unverified** | **0** | Every candidate was actively probed |
| RSS / Atom feeds auto-detected | **28** | Primary low-load discovery channel |
| XML Sitemaps detected via `robots.txt` | **15** | Secondary structured discovery channel |

## Inaccessible Sources (Honest Classification)

| ID | Organisation | URL | Observed Failure | Recommended Handling |
|---|---|---|---|---|
| `src-007` | University of Ruhuna | `https://www.ruh.ac.lk` | `SSL: CERTIFICATE_VERIFY_FAILED` | Re-check periodically; accept organiser/community submissions |
| `src-021` | CINEC Campus | `https://www.cinec.edu` | `HTTP 405` | Check alternate news URL or organiser portal |
| `src-028` | Sri Lankan Robotics Challenge (SLRC UoM) | `https://slrc.uom.lk` | DNS `getaddrinfo failed` | Seasonal subdomain dormant between annual editions; monitor `uom.lk` |
| `src-035` | AIESEC in Sri Lanka | `https://aiesec.lk` | `HTTP 308` redirect | Follow HTTP 308 in `httpx` collector and re-verify |
| `src-038` | IEEE Young Professionals Sri Lanka | `https://ieeeyp.lk` | `HTTP 403` | Respect WAF block; do not bypass; use organiser portal or `ieee.lk` |
| `src-039` | IEEE Innovation Nation Sri Lanka (INSL) | `https://innovationnation.lk` | DNS `getaddrinfo failed` | Seasonal domain; monitor via `ieee.lk` |
| `src-043` | ICTA Sri Lanka | `https://www.icta.lk` | `SSL: CERTIFICATE_VERIFY_FAILED` | Do not disable TLS verification globally; monitor status |
| `src-049` | National Institute of Education (NIE) | `https://www.nie.lk` | `HTTP 503` | Transient downtime; retry with exponential backoff |
| `src-062` | Hatch Works Sri Lanka | `https://hatch.lk` | `HTTP 308` redirect | Follow HTTP 308 in `httpx` collector and re-verify |

## Automated Monitoring Suitability

- **Tier 1 (Immediate Automated Monitoring — RSS):** 28 verified sources exposing RSS/Atom feeds (`cmb.ac.lk`, `ucsc.cmb.ac.lk`, `sjp.ac.lk`, `pdn.ac.lk`, `wyb.ac.lk`, `rjt.ac.lk`, `uwu.ac.lk`, `vau.ac.lk`, `ou.ac.lk`, `kdu.ac.lk`, `ieee.lk`, etc.).
- **Tier 2 (Sitemap + HTML Monitoring):** 33 verified public websites checked with `robots.txt` compliance and conditional `ETag`/`If-Modified-Since` GETs.
- **Tier 3 (Human / Organiser / Poster Submission Only):** Social-only student societies (Facebook/Instagram/LinkedIn pages) and WAF-blocked/SSL-broken institutional sites.

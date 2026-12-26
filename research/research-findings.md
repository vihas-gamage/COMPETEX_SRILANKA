# Sri Lankan Competition Ecosystem — Research Findings

Date: 2026-12-11 (Asia/Colombo)

## 1. Where Sri Lankan Competitions Are Actually Announced

Our investigation of 70 candidate Sri Lankan institutions, student societies, government ministries, olympiad foundations, and private/corporate organisers reveals a sharply fragmented five-tier announcement ecosystem:

1. **Dedicated Annual Microsites (`.lk` / `.org`):** Flagship tech and robotics events frequently run standalone websites—such as `codefest.lk` (SLIIT), `robofest.lk` (SLIIT), `moraxtreme.lk` (IEEE UoM), `slrc.uom.lk` (UoM E-Club), `hackx.lk` & `hackxjr.lk` (UoK IMSSA), `codesprint.lk` (IEEE IIT), `snia.lk` (SLASSCOM), `innovationnation.lk` (IEEE YP), `slaio.org` (SLAIO), and `ventureengine.lk`. These sites provide structured schedules and registration links, though many go dormant or rotate domains between annual cycles.
2. **Institutional & Ministry Portals (`.ac.lk`, `.gov.lk`, `.edu.lk`):** State universities (UoM, UoC/UCSC, USJ, UoK, Peradeniya, Ruhuna, Jaffna, Sabaragamuwa, etc.) and government bodies (Ministry of Education, NSF, SLIC, NYSC, Ministry of Environment, DGI, IChemC) announce competitions under `/news/`, `/notices/`, or downloadable PDF circulars. Deadlines are often buried inside PDF attachments or Sinhala/Tamil circulars.
3. **IEEE & Tech Community Hubs:** `ieee.lk`, `ieeeyp.lk`, `ucscieee.lk`, `codex.ieee.lk`, and `msclubsliit.org` act as high-signal aggregators for undergraduate tech competitions, pre-Xtreme coding sprints, AI hackathons, and national informatics olympiads.
4. **Social Media Posters (Facebook, Instagram, LinkedIn, WhatsApp):** The majority of inter-school debates, photography contests, smaller university hackathons, and esports qualifiers are announced primarily as JPEG/PNG graphic posters on Facebook/Instagram pages and forwarded via WhatsApp groups.
5. **Secondary Aggregators & News Portals:** Local tech/education blogs and newspapers (`ft.lk`, `dailymirror.lk`, `newswire.lk`, `1teachmore.lk`, `guruwaraya.lk`, `xtreamyouth.com`) frequently republish competition press releases, creating duplicate announcements across 3–5 sites for a single competition.

---

## 2. Typical Announcement Formats & Data Quality Challenges

- **Date-only deadlines:** Announcements overwhelmingly say *"Applications close on 14 December 2026"* or *"Deadline extended until 31 August 2026"* without specifying an exact time. In Sri Lankan practice this means **23:59:59 Asia/Colombo (UTC+05:30)** on that date.
- **Frequent deadline extensions:** Sri Lankan competitions very commonly extend registration deadlines by 3–14 days (e.g., COSL 2027 extended to 14 Dec 2026; SLIIT CodeFest 2026 CTF extended to 31 Aug 2026; InnovateX 1.0 extended from 23 Aug to 25 Aug 2026). Continuous re-checking and change-history logging are essential.
- **Separate registration vs. event dates:** Many competitions close registration 1–6 months before the grand finale (e.g., Sahasak Nimavum 2027 closes 31 Mar 2027 with awards in Oct 2027; IEEE IES GenAI Challenge closes 31 Dec 2026 with conference finals in Colombo in Nov 2027). Conversely, multi-stage competitions (like SLIIT Inter-School AI Grand Challenge) have distinct Stage 1, Stage 2, and Grand Finale dates.
- **Rich Sri Lanka-specific eligibility rules:** Eligibility rarely fits a simple "Student / Adult" dropdown. Real announcements specify:
  - *"G.C.E. A/L Science stream students"* (All Island Interschool Chemistry Quiz)
  - *"School students Grade 10 and above"* (SLIIT Inter-School AI Grand Challenge)
  - *"Ages 6–14"* (Kids Drawing Robots 2027) or *"Ages 7–24 across Primary, Secondary, University divisions"* (YAI Singapore SL Track)
  - *"Undergraduates of state and non-state universities, teams of 1–3"* (MoraXtreme)
  - *"PhD, DBA, or MPhil candidates in management and social sciences"* (HDR Pitching Competition ICBM 2027)
  - *"Sri Lankan citizens residing in Sri Lanka, TRL 4+"* (NSF Tech D Grant)
- **Trilingual announcements:** State school competitions (MoE, NYSC, Ministry of Environment, DGI) often announce in Sinhala (`ජාතික යෞවන සම්මාන`, `සොබා සේයා`, `අසිදිසි විදුමග`) and Tamil alongside or instead of English, with inconsistent Latin transliterations (`Soba Seya`, `Sahasak Nimavum`).
- **Missing or TBA prizes:** Many prestigious academic olympiads and early hackathon calls do not publish cash figures ("medals, certificates, international representation" or "Prizes TBA"). The UI must represent `null` prize values gracefully without fabricating numbers.

---

## 3. Seasonality Across the Sri Lankan Calendar

- **Dec – Feb:** National Science/Chemistry/AI/Informatics Olympiad registrations & selection exams (COSL, SLAIO, NOI/CodeX, SLBO), university conference pitching challenges (ICBM), and early-year robotics launches (SLRC).
- **Mar – May:** National invention & corporate award deadlines (Sahasak Nimavum, SLASSCOM National Ingenuity Awards), university semester-1 hackathons (CodeSprint, SLRC Finals).
- **Jun – Oct:** Peak hackathon, robotics, and youth arts season — SLIIT CodeFest, SLIIT Robofest, hackX, MoraXtreme elimination, ReidXtreme, IEEEXtreme, National Youth Awards, Venture Engine finale.
- **Nov – Dec:** International conference hackathons hosted in Colombo, school holiday AI/coding challenges, and next-year Olympiad launches.

---

## 4. Key Gaps & Product Implications for COMPETEX

| Ecosystem Gap | COMPETEX Architectural & UX Response |
|---|---|
| Announcements scattered across 70+ sites + social posters | Automated RSS/sitemap/HTML collectors **plus** first-class Poster/Link Community Submission with OCR + LLM extraction + human review queue |
| Frequent deadline extensions & stale listings | Continuous monitoring worker writing `competition_updates`, single shared Asia/Colombo status engine guaranteeing expired items never appear as Open |
| Same competition reposted on 4–5 sites/news portals | Multi-signal deduplication (`pg_trgm`, canonical URL, organiser+title normalization, embedding similarity) retaining all source links with reversible merge/split |
| Complex Sri Lankan eligibility (A/L streams, grades, age, teams) | Structured eligibility schema + interactive **"Am I eligible?"** checker against user profile |
| Heavy mobile + WhatsApp sharing behavior in Sri Lanka | Mobile-first Next.js App Router with server-rendered Open Graph metadata for rich WhatsApp previews, 44px touch targets, and light payloads |
| Trust deficit (fake/outdated posters circulating on WhatsApp) | Field-level provenance (`field_provenance`), explicit verification badges (`officially_verified` / `source_confirmed` / `community_submitted`), and visible "Last checked" stamps |

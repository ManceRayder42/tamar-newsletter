# Newsletter צוות שמיעה Optical Center – audiology research newsletter

Periodic Hebrew research digest for Optical Center's speech-language clinicians who specialise in hearing aids.
Published as a static page (GitHub Pages, `docs/`) and shared in a WhatsApp group as a poster image + link.

## Files
- `config.json` – brand, cadence, journals (tier_1 / tier_2 with PubMed abbreviations), topics, style rules. **Source of truth.**
- `fetch_pubmed.py START END OUT.json` – pulls every PubMed record for the configured journals in a date window (stdlib only).
- `issues/<YYYY-MM>/issue.json` – the content of one issue (see `issues/2026-12/issue.json` for the exact schema and tone).
- `build.py issues/<slug>/issue.json` – renders `docs/issues/<slug>/index.html`, `poster.html`, `poster.png` (needs Chrome/Chromium), `whatsapp.txt`, and points `docs/index.html` at the latest issue.
- `work/` – scratch data per run (git-ignored).

## Cadence
Every 42 days. Issue 1 = 2026-12 (published 2026-12-15, covering 2025-12-01 → 2026-11-28).
Each new issue covers from the day after the previous issue's window end until today.

## How to produce an issue
1. Find the latest `issues/*/issue.json`; read its `window_end` (or, for issue 1, 2026-11-28). If fewer than 42 days have passed since the latest issue's `published` date, stop – nothing to do.
2. `python3 fetch_pubmed.py <window_start> <today> work/<slug>/candidates.json`.
3. Screen: drop errata/editorials/letters; keep hearing-relevant records (hearing aids, fitting/verification, signal processing, OTC, cognition, outcomes, paediatrics, implants, tinnitus). Animal/basic science **only** if the authors frame findings as groundbreaking/highly significant.
4. Also search Google Scholar / the web for important items PubMed missed (in-press articles, open-access full text). Items from venues outside `config.json` tiers get the `lower_tier_journal` flag; manufacturer white papers get `white_paper`; manufacturer-run/affiliated studies get `industry_funded` (check affiliations and COI in the PubMed XML).
5. Pick **8–15** articles, grouped by the topics in `config.json` (omit empty topics).
6. For each article write, in Hebrew:
   - `title_he` (short, catchy), `title_en` (original), `journal`, `date` (Hebrew month + year), `study_type`
   - `significance`: `significant` | `not_significant` | `mixed` | `qualitative`
   - `summary`: **exactly ~4 sentences**, technical, professional terms left in English (REM, SNR, OVP, NAL-NL2, DSL, CI…). **Never quote statistics** (no p-values, effect sizes, percentages, dB improvements); say whether results were significant and describe magnitude in words.
   - `clinic`: one line – "מה זה אומר לקליניקה".
   - `url` + `link_type`: full text (`full_text`, prefer PMC or open-access DOI) if available, else the abstract (`abstract`, DOI or PubMed).
   - `flags` as needed.
7. Fill `issue_number`, `date_label`, `period`, `window_start`, `window_end`, `published`, `teaser`, `intro`, three short `highlights` (≤ 45 chars each – they go on the poster), `whatsapp_caption`.
8. `python3 build.py issues/<slug>/issue.json` and check the output renders.

## Rules
- Never send or post anything (WhatsApp, email) – the human publishes.
- Don't invent articles, findings or links. Every claim must come from the abstract/full text you actually read.

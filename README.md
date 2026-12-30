# CCS News

Automated daily briefing on global carbon capture & storage (CCS) news, plus an independent comprehensiveness-audit pipeline that measures how much CCS news the briefing routinely misses, plus a strategic-trend dashboard built from the accumulating briefing archive.

## CCS Intelligence Dashboard

[`dashboard/index.html`](dashboard/index.html) is a self-contained, decision-grade CCS intelligence product. It combines a stable project/component register, official IEA 2026 and GCCSI 2025 companion baselines, the current London Register, strict funding categories and a fully sourced event archive. Daily briefings remain the evidence stream; articles are never summed as independent projects or commitments. The page leads with collection health, deployment reality and the Australia benchmark. Architecture and scope: [`dashboard/README.md`](dashboard/README.md), [`dashboard/SCOPE.md`](dashboard/SCOPE.md) and [`docs/reliability-operations.md`](docs/reliability-operations.md).

## How the briefing reaches you

Delivery pipeline:

1. **Generate + push to main** — at 07:00 Melbourne weekdays (skipping Vic public holidays) a remote Claude Code routine generates a briefing and pushes three files to `main`:
   - `YYYY-MM-DD-ccs-briefing.html` — self-contained styled HTML, used directly as the email body.
   - `YYYY-MM-DD-ccs-briefing.md` — markdown copy (email attachment + searchable archive).
   - `audit/YYYY-MM-DD-candidates.json` — the routine's audit trace (sampler A) for the Saturday recall audit.
   The routine runs as an isolated Claude Code cloud session (its commit lands on an auto-created `claude/*` branch), so its push step uses `git push origin HEAD:main` to target `main` directly rather than a no-op `git push origin main`.
2. **Reconcile (backstop)** — `.github/workflows/reconcile-routine-branch.yml` watches `claude/**` pushes and, if a routine's work ever lands on a branch instead of `main` (as it did throughout 2026-06/07, which produced false "no briefing produced today" alerts — not a scheduler no-fire), brings the dated files onto `main` without clobbering existing ones and dispatches the email. With step 1 pushing `HEAD:main`, this is now a safety net rather than the primary path.
3. **Email** — `.github/workflows/email-briefing.yml` reads the HTML/MD and sends to `matthias.raab@co2crc.com.au` via Resend.

The generate/email split exists because the routine sandbox blocks outbound calls to api.resend.com.

A push notification fires when the briefing is pushed. The email follows within ~1 minute. If it doesn't arrive, check https://github.com/Rastadopoulos/ccs-news/actions for the workflow run.

### Manual re-send

Open the **Email CCS briefing** workflow in the Actions tab → **Run workflow** → optionally enter a date (`YYYY-MM-DD`) to re-send an old briefing, or leave blank for the latest.

## Briefing scope

8–12 items per briefing, 2–3-sentence summaries, grouped into five sections:

1. **Projects** — FIDs, milestones, capacity changes, injection updates, permit awards. Geographic coverage is mandatory and roughly proportional to public CCS news flow; the routine actively searches across Australia/APAC, North America, Europe/UK, Middle East, China, India, LatAm, and Africa each run.
2. **Policy & funding** — 45Q, EU ETS, EU CCS Directive, Net-Zero Industry Act, China carbon market, DCCEEW, DESNZ, DOE-FECM, ISO/SPE CCUS updates, plus transboundary frameworks (London Protocol Article 6, IMO MEPC, OSPAR Decision 2007/2, Australian Sea Dumping Act amendments).
3. **Technology & R&D** — capture, transport, storage, MMV/MRV, solid sorbents, membranes, mineralisation, BECCS, marine CDR.
4. **Markets & strategy** — offtakes, CDR credits, M&A, JVs/MoUs, project financing, corporate CCS strategy and roadmap announcements, cross-border / transboundary CCS deals (e.g. Barossa-Bayu-Undan Australia↔Timor-Leste), liquid-CO2 shipping infrastructure. Multinational strategy items are in-scope even without a project announcement (e.g. Mitsui's Asia-Pacific portfolio strategy, BP's hub roadmap).
5. **Media sentiment & social licence** — opinion pieces, sceptic coverage, broadcast segments, NGO/think-tank critiques, reputation-relevant items from mainstream press.

Geographic priority: Australia & APAC → North America → Europe & UK → Middle East → China → India / Latin America / Africa.

The routine includes an explicit anti-anchoring directive: items from unnamed operators (especially NOCs and Asian/MENA/LatAm state companies), unnamed projects, and non-listed publishers are equally in-scope as the named examples.

## Editing the routines

Two Claude scheduled routines drive this pipeline:

- **Production briefing routine** (schedule ID `trig_01TgsPpFGdDogXsqGQsSEeDJ`) — runs 07:00 Melbourne weekdays, writes the briefing + audit trace.
- **Shadow sampler routine** (separate scheduled task) — runs 07:30 Melbourne weekdays, writes only `audit/YYYY-MM-DD-shadow.json` for the recall audit. Uses a deliberately different model from the production routine for methodological independence.

Both prompt bodies are version-controlled in this repo:

- [`docs/routine-prompts/production.md`](docs/routine-prompts/production.md)
- [`docs/routine-prompts/shadow-sampler.md`](docs/routine-prompts/shadow-sampler.md)

The reviewed wording of the weekly dashboard is prepared with [`docs/routine-prompts/weekly-dashboard-review.md`](docs/routine-prompts/weekly-dashboard-review.md). It is a checklist and not a scheduled routine.

When changing a routine, edit it via the `schedule` skill **and** update the corresponding `.md` file in the same commit, so the repo and the live routine stay in sync. `git log -p docs/routine-prompts/` gives you the prompt revision history.

## Audit & comprehensiveness pipeline

The briefing's retrieval quality is measured by an independent pipeline running alongside the routine. The Saturday audit adjudicates relevance before constructing its denominator and reports precision, relevant recall, decision-relevant recall and breakdowns by geography, source class and content type. Chapman capture-recapture is retained only as an experimental diagnostic; sampler dependence and unequal catchability prevent an authoritative absolute-recall claim.

Samplers feeding the audit:

| ID | Sampler | How |
|---|---|---|
| A | Production routine | The briefing itself, via the `audit/${TODAY}-candidates.json` trace |
| B | RSS floor | `scripts/rss_collector.py` polls ~30 RSS/Atom feeds (`config/feeds.yml`), filters on CCS keywords, applies the 24h/72h window |
| C | Google Alerts | `scripts/alerts_ingest.py` polls a dedicated Gmail mailbox via IMAP every 30 min, parses Google Alerts emails — see [`docs/google-alerts.md`](docs/google-alerts.md) for the 30 configured alerts |
| D | Shadow LLM | Separate scheduled Claude routine, concept-based queries, different model from production. Writes `audit/${TODAY}-shadow.json` only |
| E | Shelly Murrell digest | Already pulled by the production routine's Step 2b; trace entries tagged `found_via=shelly_digest` |
| F | IEAGHG Weekly News | Already pulled by the production routine's Step 2b-2 (Outlook folder "IEAGHG news"); trace entries tagged `found_via=ieaghg_newsletter` |

Workflows (all in `.github/workflows/`):

- `email-briefing.yml` — fires on push of `*-ccs-briefing.{html,md}` to `main`, or via dispatch from `reconcile-routine-branch.yml`; emails the briefing via Resend.
- `reconcile-routine-branch.yml` — fires on push to `claude/**`. Backstop: if a routine's work lands on a branch instead of `main`, brings routine-authored dated files (incl. `*-shadow.json`) onto `main` without clobbering existing files, then dispatches `email-briefing.yml` per reconciled date. Since the routines now push `HEAD:main`, this normally no-ops.
- `late-file-check.yml` — cron 07:50 Melbourne weekdays. Soft "not in yet" nudge if the day's files haven't reached `main`; 40 min before the dead-man's switch. Gates on which cron fired, not the local hour: GitHub's scheduler runs crons late, and on 2026-08-25 the out-of-phase cron drifted into hour 07, passed an hour-only guard and nudged at 07:05 while the 07:00 routine was still running.
- `rss-floor.yml` — cron 07:00 Melbourne weekdays. Writes `audit/${TODAY}-rss.json` and updates `audit/candidates.db`.
- `alerts-ingest.yml` — cron every 30 min during business hours. Requires `GMAIL_ADDRESS` + `GMAIL_APP_PASSWORD` secrets + `ALERTS_INGEST_ENABLED=true` repo variable.
- `weekly-audit.yml` — cron 08:00 Sat Melbourne. Renders `audit/${SAT}-recall-report.{html,md}`, rebuilds the dashboard, and dispatches both email workflows. The suite runs on **both sides** of the rebuild — once against the committed inputs, once against the freshly regenerated `dashboard/data` — so a data-integrity guard blocks the weekly commit rather than shipping a wrong dashboard. Gating only before the rebuild was not enough: that pass runs against data the rebuild is about to overwrite, so a bad derived figure was committed by the very run that produced it and went red only the *following* Saturday (2026-08-25). A `notify-failure` job emails an alert (naming the failing tests) when a *scheduled* run fails — without it the whole chain fails silently, as it did for three consecutive Saturdays from 2026-08-08 to -22. Manual: Actions tab → Weekly recall audit → Run workflow.
- `email-audit.yml` — fires on push of a new audit report; emails it via Resend.
- `deadman-check.yml` — cron 08:30 Melbourne weekdays. Alerts by email if today's briefing (`${TODAY}-ccs-briefing.md`) or shadow trace (`audit/${TODAY}-shadow.json`) is missing from `main`. Since `reconcile-routine-branch.yml` now delivers the routines' branch pushes, a genuine alert here means the routine truly did not run (check its run history in Claude Code) — not a branch mis-push. Skips weekends and Vic public holidays; the holiday list must be kept in sync with the production prompt.
- `authoritative-source-monitor.yml` — weekly deterministic fingerprints for official baselines, registers, regulators and a geographically broader operator/technology set; structured changes and human-review alerts land under `dashboard/data/monitoring/`.
- `collection-backfill.yml` — manual retry of the deterministic sampler floor after an impaired date, with retained coverage/retry artefacts.

Dedup contract shared by all samplers: `scripts/_canon.py` — canonical URL (strip safelinks/tracking, lowercase host) plus fuzzy headline match (Jaccard ≥ 0.7 on tokenised, stopword-stripped headline).

If adjudicated high-priority floor recall (`|A ∩ B★| / |B★|`) drops below 90% in any week, treat it as a plumbing alert. Do not apply the threshold to unadjudicated newsletter landing pages, tickers, off-topic “CCS” meanings or other noisy candidates.

For the Chapman estimator's theory and per-week metric definitions, see the comments in [`scripts/weekly_audit.py`](scripts/weekly_audit.py).

## Setup & operations references

- [`docs/secrets.md`](docs/secrets.md) — repo secrets and variables inventory, rotation guidance.
- [`docs/google-alerts.md`](docs/google-alerts.md) — the 30 currently-configured Google Alerts with category groupings and maintenance notes.
- [`docs/routine-prompts/`](docs/routine-prompts/) — version-controlled copies of both Claude scheduled-task prompts.
- [`SETUP.md`](SETUP.md) — Resend wiring, local auto-pull LaunchAgent (and its Full Disk Access grant), daylight-saving swap reminders.

## Daylight-saving swap

Cron expressions run in UTC. Manual swap twice a year:

| | AEST (Apr–Oct, UTC+10) | AEDT (Oct–Apr, UTC+11) |
|---|---|---|
| Production briefing routine | `0 21 * * 0-4` | `0 20 * * 0-4` |
| Shadow sampler routine | `30 21 * * 0-4` | `30 20 * * 0-4` |
| `rss-floor.yml` | `0 21 * * 0-4` | `0 20 * * 0-4` |
| `weekly-audit.yml` | `0 22 * * 5` | `0 21 * * 5` |
| `alerts-ingest.yml` | `*/30 20-23 * * *` + `*/30 0-12 * * *` | no swap needed (runs in UTC business-hours band) |
| `deadman-check.yml` / `late-file-check.yml` | no swap needed (both crons registered; each job self-gates on `github.event.schedule` — the cron literal that fired — matched against Melbourne's current UTC offset) | — |

Calendar reminders: early October to switch to AEDT, early April to switch back.

## Annual maintenance

- Refresh the Victorian public-holiday list in both routine prompts each January.
- Quarterly: scan the most recent Saturday audit's source-coverage matrix; verify `config/feeds.yml` doesn't have stale URLs; review `docs/google-alerts.md` for low-yield alerts to drop.

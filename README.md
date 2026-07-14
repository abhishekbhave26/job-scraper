# Career Job Matcher

A complete local Streamlit application that discovers jobs from a filtered careers URL, downloads descriptions, transparently ranks them against your criteria, and stores results only on your computer.

## Features

- Workday support including branded hosts such as `nvidia.wd5.nvidiajobs.com`, with multi-signal detection, structured search pagination, and structured job details.
- Greenhouse and Lever public API adapters, generic JSON-LD/HTML discovery, and a headless Playwright fallback.
- Exact phrase and word-boundary matching; any/all/rank-all modes; title, location, preferred, and excluded criteria.
- Explainable 0–100 scores, contextual excerpts, CSV/JSON downloads, live progress, per-job failure isolation, and cancellation checkpoints.
- Local SQLite caching, saved searches, scan history, diagnostics, rotating logs, and optional local sentence-transformer support.
- URL validation blocks file URLs, credentials, localhost, loopback, private, and link-local targets.

## Prerequisites

- Python 3.11 or newer
- pip
- Chromium installed through Playwright

### Windows PowerShell

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
playwright install chromium
```

For optional local semantic matching:

```powershell
pip install sentence-transformers
```

### macOS and Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
playwright install chromium
```

## Run

```bash
streamlit run app.py
```

Open <http://localhost:8501>.

## Typical usage

1. Open a careers website and apply category, location, or other filters.
2. Copy the complete resulting URL and paste it into New Scan.
3. Add required, preferred, and excluded keywords plus optional titles and locations.
4. Click **Analyze Jobs**, inspect ranked results, and export CSV or JSON.

NVIDIA uses branded Workday domains such as `nvidia.wd5.nvidiajobs.com`. Detection uses hostname patterns, page markup, candidate paths, and structured endpoint signals rather than relying only on `myworkdayjobs.com`. No stale filtered URL is hard-coded.

## Quality commands

```bash
pytest
ruff check .
ruff format --check .
```

## Configuration

All settings are optional: `CAREER_MATCHER_DB_PATH`, `CAREER_MATCHER_LOG_LEVEL`, `CAREER_MATCHER_HEADLESS`, `CAREER_MATCHER_REQUEST_TIMEOUT`, `CAREER_MATCHER_MAX_CONCURRENCY`, and `CAREER_MATCHER_CACHE_HOURS`. See `.env.example`; `.env` is not required.

## Local files and privacy

- Database: `data/career_matcher.db`
- Rotating log: `logs/career_matcher.log`
- Exports: produced by browser download buttons (your browser chooses the destination)

Processing happens locally. Job data and profile text are not sent to external AI services. If enabled, the semantic model runs locally after its initial model download. No telemetry, analytics, cookies, credentials, or page bodies are persisted.

## Known limitations

Career-site implementations and Workday tenant behavior vary and may change. Some filters live only in browser state and may require Playwright; diagnostics report whether preservation was verifiable. Sites may block automation, and this application does not bypass CAPTCHAs, authentication, access controls, or paywalls. Login-only jobs are unsupported. Description section labels are inconsistent. Cancellation is cooperative and occurs between requests. Semantic scores are approximate relevance measures—not hiring or interview probabilities.

The adapters and offline fixtures validate the request shapes, but NVIDIA's current production response and its tenant-specific filter payload still require real-world validation from the user's network.


# Bark.com AI Lead Agent — PoC

An autonomous agent that scrapes Bark.com for service requests, scores them against your Ideal Customer Profile using an LLM, and generates personalised pitches for high-quality leads.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        agent.py                              │
│               (Orchestrator / CLI entry point)               │
└───────────┬─────────────────────────────────┬───────────────┘
            │                                 │
            ▼                                 ▼
┌────────────────────┐             ┌───────────────────────────┐
│    scraper.py       │             │      ai_evaluator.py       │
│                     │             │                           │
│  Playwright browser │ ──leads──▶ │  score_lead()             │
│  Google OAuth login │    JSON     │    → ICP match 0.0–1.0    │
│  Cookie session     │             │  generate_pitch()          │
│  Human simulation   │             │    → 3-para personalised  │
│  Multi-page crawl   │             │                           │
└────────────────────┘             └───────────────────────────┘
```

## Files

| File | Purpose |
|------|---------|
| `scraper.py` | Playwright-based scraper with human-like behaviour |
| `ai_evaluator.py` | Groq API: lead scoring + pitch generation |
| `agent.py` | CLI orchestrator tying everything together |
| `dashboard.html` | Visual results dashboard (open in browser) |
| `requirements.txt` | Python dependencies |
| `.env` | API keys and credentials (never commit this) |

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Set up your `.env` file

Create a `.env` file in the project root:

```
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxx
BARK_EMAIL=you@gmail.com
```

> No `BARK_PASSWORD` needed — Bark uses Google OAuth login.
> Get your Groq API key free at https://console.groq.com

### 3. Run in demo mode (no Bark login needed)

Best first test — uses 5 built-in sample leads, only calls Groq API:

```bash
python ai_evaluator.py
```

Or via the full orchestrator:

```bash
python agent.py --mode demo
```

Outputs:
- `leads_raw.json` — raw scraped leads
- `leads_evaluated.json` — scores + pitches
- Terminal summary table

### 4. Run live mode (real Bark.com scrape)

```bash
python agent.py --mode live
```

A browser window will open. You will see this prompt in your terminal:

```
>> Browser opened. Please log in with Google manually.
>> Press ENTER here once you're fully logged in...
```

1. Click **Login with Google** in the browser
2. Complete Google login normally
3. Wait until you are on the Bark dashboard
4. Press **ENTER** in the terminal

Session cookies are saved to `bark_session.json` — subsequent runs skip the manual login step automatically.

### 5. Re-evaluate existing leads (no re-scrape)

```bash
python agent.py --mode evaluate-only
```

### 6. View dashboard

Start a local server and open in browser:

```bash
python -m http.server 8000
```

Then visit: `http://localhost:8000/dashboard.html`

> You must use `python -m http.server` rather than opening the HTML file directly,
> because the dashboard fetches `leads_evaluated.json` and browsers block
> local file reads for security reasons.

---

## Requirements

```
playwright>=1.44.0
groq>=0.9.0
python-dotenv>=1.0.0
```

---

## Configuration

Edit `ai_evaluator.py` to customise your Ideal Customer Profile:

```python
IDEAL_CUSTOMER_PROFILE = {
    "service_type": "High-end Web Development",
    "min_budget": 2000,
    "preferred_categories": ["Web Development", "E-commerce", ...],
    "preferred_keywords": ["custom", "bespoke", "api", "react", ...],
    "negative_keywords": ["cheap", "template", "wix", ...],
    "description": "Your agency profile here...",
}
```

Also update `PROVIDER_BIO` with your agency's actual description.

**Groq model options** (set in `ai_evaluator.py`):

| Model | Best for |
|-------|----------|
| `llama-3.3-70b-versatile` | Best quality — recommended |
| `llama-3.1-8b-instant` | Faster, good for scoring only |
| `mixtral-8x7b-32768` | Large context window |

---

## Login — Google OAuth Flow

Bark.com does not use traditional email + password login. Accounts created
via Google sign-in have no password. The scraper handles this using a
**saved cookie session**:

1. First run — manual Google login in the opened browser window
2. Session saved to `bark_session.json`
3. All future runs — cookies loaded automatically, no manual step

If the session expires (usually after a few days), the scraper detects
the redirect to the login page and prompts you to log in manually again.

---

## Bot Detection Mitigations

The scraper implements several evasion techniques:

| Technique | Implementation |
|-----------|---------------|
| Random delays | `human_delay(min_ms, max_ms)` between every action |
| Human typing | Per-character delay at 60–120 WPM equivalent |
| Mouse path simulation | Bezier-like curved movement with wobble |
| Random scrolling | Mimics reading behaviour between page loads |
| Stealth browser | `navigator.webdriver` masked, realistic UA/headers |
| Natural referer chain | Navigates through site rather than direct URL jumps |

> For production use, consider adding residential proxy rotation and
> a CAPTCHA solving service (e.g., 2captcha, CapSolver).

---

## AI Scoring Schema

Each lead is scored and returns:

```json
{
  "score": 0.95,
  "reasoning": "Perfect ICP match: complex full-stack MVP...",
  "matched_signals": ["React + Django", "Seed funded", "Long-term partner"],
  "risk_flags": [],
  "estimated_budget_fit": "high",
  "recommended_action": "pitch"
}
```

Leads with `score > 0.8` automatically receive a generated 3-paragraph
pitch referencing at least 2 specific details from the client's request.

---

## Ethical & Legal Notes

- This PoC is intended for **demonstration purposes** only.
- Always review Bark.com's Terms of Service before scraping.
- Automated access to third-party platforms may violate their ToS.
- Consider using Bark's official API or partnership programme for production use.
- Generated pitches should be reviewed by a human before sending.

---

## Output Files

```
leads_raw.json          ← Raw scraped lead data
leads_evaluated.json    ← Scored leads with pitches
bark_session.json       ← Saved browser session (never commit)
agent_run_YYYYMMDD.log  ← Timestamped run log
dashboard.html          ← Open via local server for visual review
```

## .gitignore — what to exclude

```
.env
bark_session.json
leads_raw.json
leads_evaluated.json
*.log
__pycache__/
*.pyc
venv/
.venv/
.DS_Store
Thumbs.db
```
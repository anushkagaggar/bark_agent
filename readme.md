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
│  Login flow         │    JSON     │    → ICP match 0.0–1.0    │
│  Human simulation   │             │  generate_pitch()          │
│  Multi-page crawl   │             │    → 3-para personalised  │
└────────────────────┘             └───────────────────────────┘
```

## Files

| File | Purpose |
|------|---------|
| `scraper.py` | Playwright-based scraper with human-like behaviour |
| `ai_evaluator.py` | Anthropic API: lead scoring + pitch generation |
| `agent.py` | CLI orchestrator tying everything together |
| `dashboard.html` | Visual results dashboard (open in browser) |
| `requirements.txt` | Python dependencies |

---

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Set environment variables

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
export BARK_EMAIL="your@email.com"
export BARK_PASSWORD="yourpassword"
```

### 3. Run in demo mode (no Bark login needed)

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

### 5. Re-evaluate existing leads (no re-scrape)

```bash
python agent.py --mode evaluate-only
```

### 6. View dashboard

Open `dashboard.html` in a browser to explore all evaluated leads interactively.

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

> **Note**: For production use, consider adding residential proxy rotation and a CAPTCHA solving service (e.g., 2captcha, CapSolver).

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

Leads with `score > 0.8` automatically receive a generated 3-paragraph pitch that references at least 2 specific details from the client's request.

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
agent_run_YYYYMMDD.log  ← Timestamped run log
dashboard.html          ← Open in browser for visual review
```
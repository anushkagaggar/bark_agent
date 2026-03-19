"""
Bark.com Lead Agent — Main Orchestrator
Ties together scraping, AI scoring, and pitch generation.

Usage:
  python agent.py --mode demo          # Use sample data (no login needed)
  python agent.py --mode live          # Full live scrape + evaluate
  python agent.py --mode evaluate-only # Score from existing leads_raw.json
"""

import asyncio
import argparse
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(f"agent_run_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"),
    ],
)
log = logging.getLogger(__name__)


def print_banner():
    print("""
╔══════════════════════════════════════════════════════════════╗
║          BARK.COM AI LEAD AGENT  v1.0                        ║
║          Scrape → Score → Pitch                              ║
╚══════════════════════════════════════════════════════════════╝
""")


def print_results_summary(results: list[dict]):
    print("\n" + "═"*65)
    print("  EVALUATION COMPLETE")
    print("═"*65)

    high  = [r for r in results if r["evaluation"]["score"] > 0.8]
    med   = [r for r in results if 0.5 < r["evaluation"]["score"] <= 0.8]
    low   = [r for r in results if r["evaluation"]["score"] <= 0.5]

    print(f"\n  Total leads evaluated : {len(results)}")
    print(f"  🟢 High priority (>0.8): {len(high)}")
    print(f"  🟡 Medium (0.5–0.8)    : {len(med)}")
    print(f"  🔴 Low (<0.5)          : {len(low)}")
    print(f"  ✉️  Pitches drafted     : {sum(1 for r in results if r['pitched'])}")

    if high:
        print("\n" + "─"*65)
        print("  TOP PRIORITY LEADS")
        print("─"*65)
        for r in high:
            e = r["evaluation"]
            lead = r["lead"]
            score_bar = "█" * int(e["score"] * 10) + "░" * (10 - int(e["score"] * 10))
            print(f"\n  [{score_bar}] {e['score']:.2f}  {lead['title'][:55]}")
            print(f"  Budget: {lead['budget']}  |  Location: {lead['location']}")
            print(f"  Signals: {', '.join(e.get('matched_signals', [])[:3])}")
            print(f"  {e['reasoning'][:110]}...")
            if r["pitch"]:
                lines = r["pitch"].split("\n")
                print(f"\n  ✉️  PITCH:\n  {lines[0][:110]}...")

    print("\n" + "═"*65)
    print("  Outputs: leads_raw.json  |  leads_evaluated.json")
    print("═"*65 + "\n")


async def run_demo_mode():
    """Run with built-in sample leads — no Bark login required."""
    from ai_evaluator import DEMO_LEADS, evaluate_leads

    log.info("Running in DEMO MODE with 5 sample leads...")

    # Save fake raw leads
    with open("leads_raw.json", "w") as f:
        json.dump(DEMO_LEADS, f, indent=2)

    results = await evaluate_leads(DEMO_LEADS)
    print_results_summary(results)
    return results


async def run_live_mode(email: str, password: str):
    """Full pipeline: scrape Bark.com then evaluate."""
    from scraper import run_scraper
    from ai_evaluator import evaluate_leads

    log.info("Running in LIVE MODE — scraping Bark.com...")
    leads = await run_scraper(email, password)

    if not leads:
        log.error("No leads scraped. Exiting.")
        return []

    log.info(f"Scraped {len(leads)} leads. Starting AI evaluation...")
    results = await evaluate_leads(leads)
    print_results_summary(results)
    return results


async def run_evaluate_only():
    """Load existing leads_raw.json and evaluate."""
    from ai_evaluator import evaluate_leads

    path = Path("leads_raw.json")
    if not path.exists():
        log.error("leads_raw.json not found. Run --mode live first.")
        return []

    with open(path) as f:
        leads = json.load(f)

    log.info(f"Loaded {len(leads)} leads from file. Starting evaluation...")
    results = await evaluate_leads(leads)
    print_results_summary(results)
    return results


def main():
    print_banner()
    parser = argparse.ArgumentParser(description="Bark.com AI Lead Agent")
    parser.add_argument(
        "--mode",
        choices=["demo", "live", "evaluate-only"],
        default="demo",
        help="Operation mode",
    )
    parser.add_argument("--email", default=os.getenv("BARK_EMAIL"), help="Bark.com email")
    parser.add_argument("--password", default=os.getenv("BARK_PASSWORD"), help="Bark.com password")
    args = parser.parse_args()

    if args.mode == "demo":
        asyncio.run(run_demo_mode())

    elif args.mode == "live":
        if not args.email or not args.password:
            log.error("BARK_EMAIL and BARK_PASSWORD must be set for live mode.")
            sys.exit(1)
        asyncio.run(run_live_mode(args.email, args.password))

    elif args.mode == "evaluate-only":
        asyncio.run(run_evaluate_only())


if __name__ == "__main__":
    main()
"""
Bark.com Lead Scraping Agent
Uses Playwright with human-like behavior to avoid bot detection.
"""

import asyncio
import random
import json
import logging
from datetime import datetime
from typing import Optional
from dataclasses import dataclass, asdict

from playwright.async_api import async_playwright, Page, BrowserContext

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


# ─── Data Models ────────────────────────────────────────────────────────────

@dataclass
class Lead:
    id: str
    title: str
    description: str
    budget: str
    location: str
    posted_at: str
    category: str
    raw_url: str
    scraped_at: str = ""

    def __post_init__(self):
        self.scraped_at = datetime.utcnow().isoformat()

    def to_dict(self):
        return asdict(self)


# ─── Human Behavior Simulation ───────────────────────────────────────────────

async def human_delay(min_ms: int = 500, max_ms: int = 2500):
    """Random delay that mimics human reading/thinking time."""
    await asyncio.sleep(random.uniform(min_ms / 1000, max_ms / 1000))


async def human_type(page: Page, selector: str, text: str):
    """Type text character-by-character with random WPM variation."""
    await page.click(selector)
    await human_delay(200, 600)
    for char in text:
        await page.keyboard.type(char)
        # Vary typing speed: 60–120 WPM = 8–25ms per char
        await asyncio.sleep(random.uniform(0.06, 0.22))
    await human_delay(100, 300)


async def human_mouse_move(page: Page, x: int, y: int):
    """Move mouse in a curved, non-linear path."""
    current = await page.evaluate("() => ({x: window.mouseX || 0, y: window.mouseY || 0})")
    steps = random.randint(8, 20)
    for i in range(steps):
        t = i / steps
        # Bezier-like curve with slight wobble
        nx = current["x"] + (x - current["x"]) * t + random.uniform(-5, 5)
        ny = current["y"] + (y - current["y"]) * t + random.uniform(-5, 5)
        await page.mouse.move(nx, ny)
        await asyncio.sleep(random.uniform(0.01, 0.04))
    await page.mouse.move(x, y)


async def random_scroll(page: Page):
    """Scroll page naturally like a human browsing."""
    scroll_amount = random.randint(200, 600)
    direction = random.choice([1, 1, 1, -1])  # mostly down
    await page.evaluate(f"window.scrollBy(0, {scroll_amount * direction})")
    await human_delay(300, 900)


# ─── Browser Setup ───────────────────────────────────────────────────────────

async def create_stealth_browser() -> tuple:
    """
    Launch a Playwright browser with stealth settings.
    Returns (playwright, browser, context, page).
    """
    pw = await async_playwright().start()

    browser = await pw.chromium.launch(
        headless=False,  # Set True for production; False for debugging
        args=[
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox",
            "--disable-infobars",
            "--window-size=1366,768",
        ],
    )

    context = await browser.new_context(
        viewport={"width": 1366, "height": 768},
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        locale="en-GB",
        timezone_id="Europe/London",
        permissions=["geolocation"],
        extra_http_headers={
            "Accept-Language": "en-GB,en;q=0.9",
            "sec-ch-ua": '"Chromium";v="124", "Google Chrome";v="124"',
            "sec-ch-ua-platform": '"Windows"',
        },
    )

    # Mask navigator.webdriver
    await context.add_init_script("""
        Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
        Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
        Object.defineProperty(navigator, 'languages', { get: () => ['en-GB', 'en'] });
        window.chrome = { runtime: {} };
    """)

    page = await context.new_page()
    return pw, browser, context, page


# ─── Login Flow ──────────────────────────────────────────────────────────────

async def login(page: Page, email: str, password: str) -> bool:
    """Log into Bark.com with human-like interaction."""
    log.info("Navigating to Bark.com login page...")
    await page.goto("https://www.bark.com/en/gb/login/", wait_until="networkidle")
    await human_delay(1500, 3000)

    # Handle cookie consent if present
    try:
        consent_btn = page.locator("button:has-text('Accept'), button:has-text('Accept All')")
        if await consent_btn.count() > 0:
            await consent_btn.first.click()
            await human_delay(500, 1200)
            log.info("Cookie consent accepted.")
    except Exception:
        pass

    # Fill email
    log.info("Entering credentials...")
    await human_type(page, 'input[name="email"], input[type="email"]', email)
    await human_delay(400, 900)

    # Fill password
    await human_type(page, 'input[name="password"], input[type="password"]', password)
    await human_delay(600, 1400)

    # Move mouse to submit button naturally then click
    submit = page.locator('button[type="submit"], input[type="submit"]').first
    box = await submit.bounding_box()
    if box:
        await human_mouse_move(page, box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    await submit.click()

    # Wait for redirect / dashboard
    try:
        await page.wait_for_url("**/dashboard/**", timeout=15000)
        log.info("Login successful.")
        return True
    except Exception:
        log.error("Login failed — check credentials or CAPTCHA encountered.")
        return False


# ─── Lead Scraping ───────────────────────────────────────────────────────────

async def navigate_to_leads(page: Page):
    """Navigate to the buyer requests / leads section."""
    log.info("Navigating to buyer requests...")
    await human_delay(1000, 2500)
    await random_scroll(page)

    # Try direct URL first
    await page.goto("https://www.bark.com/en/gb/requests/", wait_until="networkidle")
    await human_delay(2000, 4000)
    await random_scroll(page)


async def extract_lead_cards(page: Page) -> list[dict]:
    """Extract raw lead data from the current page."""
    leads_raw = await page.evaluate("""
        () => {
            const cards = document.querySelectorAll(
                '.request-card, .lead-card, [data-testid="request-item"], .buyer-request'
            );
            return Array.from(cards).map((card, idx) => ({
                id: card.dataset.id || card.dataset.requestId || `lead_${idx}`,
                title: (card.querySelector('.title, h2, h3, .request-title') || {}).innerText || '',
                description: (card.querySelector('.description, .summary, p') || {}).innerText || '',
                budget: (card.querySelector('.budget, .price, [class*="budget"]') || {}).innerText || '',
                location: (card.querySelector('.location, [class*="location"]') || {}).innerText || '',
                category: (card.querySelector('.category, .tag') || {}).innerText || '',
                posted_at: (card.querySelector('time, .posted, [class*="date"]') || {}).innerText || '',
                raw_url: (card.querySelector('a') || {}).href || window.location.href,
            }));
        }
    """)

    log.info(f"Found {len(leads_raw)} lead cards on page.")
    return leads_raw


async def scrape_leads(page: Page, max_pages: int = 3) -> list[Lead]:
    """Scrape multiple pages of leads."""
    all_leads = []

    for page_num in range(max_pages):
        log.info(f"Scraping page {page_num + 1}...")
        raw = await extract_lead_cards(page)

        for r in raw:
            if r.get("title"):
                lead = Lead(
                    id=r["id"],
                    title=r["title"].strip(),
                    description=r["description"].strip(),
                    budget=r["budget"].strip(),
                    location=r["location"].strip(),
                    category=r["category"].strip(),
                    posted_at=r["posted_at"].strip(),
                    raw_url=r["raw_url"],
                )
                all_leads.append(lead)

        # Try to go to next page
        next_btn = page.locator('a[rel="next"], button:has-text("Next"), .pagination-next')
        if await next_btn.count() == 0:
            log.info("No more pages found.")
            break

        await random_scroll(page)
        await human_delay(1000, 2500)
        await next_btn.first.click()
        await page.wait_for_load_state("networkidle")
        await human_delay(2000, 4000)

    log.info(f"Total leads scraped: {len(all_leads)}")
    return all_leads


# ─── Main Entry ──────────────────────────────────────────────────────────────

async def run_scraper(email: str, password: str) -> list[dict]:
    pw, browser, context, page = await create_stealth_browser()
    leads = []

    try:
        success = await login(page, email, password)
        if not success:
            return []

        await navigate_to_leads(page)
        leads = await scrape_leads(page, max_pages=3)

        # Save raw data
        output = [l.to_dict() for l in leads]
        with open("leads_raw.json", "w") as f:
            json.dump(output, f, indent=2)
        log.info("Raw leads saved to leads_raw.json")
        return output

    finally:
        await human_delay(500, 1000)
        await context.close()
        await browser.close()
        await pw.stop()


if __name__ == "__main__":
    import os
    email = os.getenv("BARK_EMAIL", "your@email.com")
    password = os.getenv("BARK_PASSWORD", "yourpassword")
    asyncio.run(run_scraper(email, password))
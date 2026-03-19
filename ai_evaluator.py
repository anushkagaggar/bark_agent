"""
AI Lead Evaluator — Bark.com Agent
Scores leads against an Ideal Customer Profile and generates personalized pitches.
"""

import json
import re
import logging
from typing import Optional
from groq import Groq

log = logging.getLogger(__name__)
from dotenv import load_dotenv
load_dotenv()
IDEAL_CUSTOMER_PROFILE = {
    "service_type": "High-end Web Development",
    "min_budget": 2000,
    "preferred_categories": [
        "Web Development", "E-commerce", "Web Design",
        "Custom Software", "App Development", "SaaS", "CMS"
    ],
    "preferred_keywords": [
        "custom", "bespoke", "complex", "integration", "api",
        "react", "next.js", "django", "full stack", "scalable",
        "e-commerce", "shopify", "wordpress", "redesign", "mvp"
    ],
    "negative_keywords": [
        "logo only", "flyer", "print", "cheap", "quick fix",
        "template", "wix", "squarespace", "small budget"
    ],
    "preferred_locations": [],
    "description": (
        "We specialise in bespoke web applications, e-commerce platforms, "
        "and complex integrations for SMEs and startups. Ideal projects are "
        "over £2,000, require custom development, and value quality over speed."
    ),
}

PROVIDER_BIO = """
We are a boutique web development studio with 8 years of experience delivering 
high-end digital products for ambitious businesses. Our core expertise includes:
- Custom React & Next.js web applications
- Scalable e-commerce platforms (Shopify, WooCommerce, custom)
- API design & third-party integrations
- Django & Node.js backends
We've shipped 120+ projects and pride ourselves on clear communication, 
on-time delivery, and genuinely understanding client business goals.
"""

# FIX: comment updated — this is Groq, not Anthropic
def get_client() -> Groq:
    return Groq()  # reads GROQ_API_KEY automatically


SCORING_SYSTEM_PROMPT = """You are an expert business development analyst for a web development agency.
Your job is to score inbound service leads from Bark.com against an Ideal Customer Profile (ICP).

Respond ONLY with a valid JSON object — no markdown fences, no preamble. 
The JSON must have exactly these keys:
{
  "score": <float 0.0-1.0>,
  "reasoning": "<2-3 sentence explanation>",
  "matched_signals": ["<signal1>", "<signal2>"],
  "risk_flags": ["<flag1>"],
  "estimated_budget_fit": "<low|medium|high>",
  "recommended_action": "<skip|review|pitch>"
}"""


def build_scoring_prompt(lead: dict, icp: dict) -> str:
    return f"""
## Ideal Customer Profile
{json.dumps(icp, indent=2)}

## Incoming Lead
- Title: {lead.get('title', 'N/A')}
- Category: {lead.get('category', 'N/A')}
- Location: {lead.get('location', 'N/A')}
- Budget: {lead.get('budget', 'N/A')}
- Description:
{lead.get('description', 'N/A')}

Score this lead from 0.0 to 1.0 based on how well it matches our ICP.
Consider: budget fit, project complexity, technology fit, and negative signals.
"""


# FIX 1: type hint corrected from Optional[anthropic.Anthropic] to Optional[Groq]
async def score_lead(lead: dict, client: Optional[Groq] = None) -> dict:
    """Score a single lead using the Groq API."""
    if client is None:
        client = get_client()

    prompt = build_scoring_prompt(lead, IDEAL_CUSTOMER_PROFILE)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": SCORING_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            max_tokens=600,
            temperature=0.3,  # low temp = consistent JSON output
        )
        raw = response.choices[0].message.content.strip()
        raw = re.sub(r"```json|```", "", raw).strip()
        result = json.loads(raw)
        result["lead_id"] = lead.get("id", "unknown")
        result["lead_title"] = lead.get("title", "")
        return result

    except json.JSONDecodeError as e:
        log.error(f"JSON parse error for lead {lead.get('id')}: {e}")
        return {
            "lead_id": lead.get("id"),
            "lead_title": lead.get("title"),
            "score": 0.0,
            "reasoning": "Failed to parse AI response.",
            "matched_signals": [],
            "risk_flags": ["parse_error"],
            "estimated_budget_fit": "low",
            "recommended_action": "skip",
        }
    except Exception as e:
        log.error(f"API error scoring lead {lead.get('id')}: {e}")
        raise


PITCH_SYSTEM_PROMPT = """You are an expert business development writer for a boutique web development agency.
Your job is to write a personalized, compelling pitch for a Bark.com service request.

Rules:
1. Write exactly 3 paragraphs.
2. Reference at least TWO specific details from the client's request (use their exact words where natural).
3. Be warm, professional, and confident - not salesy or generic.
4. Show genuine understanding of their business problem.
5. End with a clear, low-pressure call to action.
6. Do NOT use bullet points or headers - pure prose only.
7. Keep the total pitch under 280 words.

Respond ONLY with the pitch text - no preamble, no JSON."""


def build_pitch_prompt(lead: dict, score_data: dict) -> str:
    return f"""
## Our Agency
{PROVIDER_BIO}

## Client Request
- Title: {lead.get('title')}
- Location: {lead.get('location')}
- Budget: {lead.get('budget')}
- Description:
{lead.get('description')}

## AI Scoring Notes
Matched signals: {', '.join(score_data.get('matched_signals', []))}
Reasoning: {score_data.get('reasoning', '')}

Write a personalized 3-paragraph pitch that references at least two specific details from the client's description.
"""


# FIX 2: type hint corrected from Optional[anthropic.Anthropic] to Optional[Groq]
# FIX 3: replaced client.messages.create() (Anthropic syntax) with client.chat.completions.create() (Groq syntax)
# FIX 4: replaced response.content[0].text (Anthropic) with response.choices[0].message.content (Groq/OpenAI)
async def generate_pitch(
    lead: dict,
    score_data: dict,
    client: Optional[Groq] = None
) -> str:
    """Generate a personalized pitch for a high-scoring lead."""
    if client is None:
        client = get_client()

    if score_data.get("score", 0) <= 0.8:
        return ""

    prompt = build_pitch_prompt(lead, score_data)

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": PITCH_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7,  # higher temp for more natural pitch writing
        )
        pitch = response.choices[0].message.content.strip()
        log.info(f"Pitch generated for lead: {lead.get('title')[:50]}...")
        return pitch

    except Exception as e:
        log.error(f"Pitch generation error for lead {lead.get('id')}: {e}")
        raise


async def evaluate_leads(leads: list[dict]) -> list[dict]:
    """Score all leads, then generate pitches for top matches."""
    client = get_client()
    results = []

    log.info(f"Evaluating {len(leads)} leads against ICP...")

    for i, lead in enumerate(leads):
        log.info(f"  [{i+1}/{len(leads)}] Scoring: {lead.get('title', 'Untitled')[:60]}")

        score_data = await score_lead(lead, client)
        pitch = ""

        if score_data["score"] > 0.8:
            log.info(f"    High score ({score_data['score']:.2f}) - generating pitch...")
            pitch = await generate_pitch(lead, score_data, client)

        results.append({
            "lead": lead,
            "evaluation": score_data,
            "pitch": pitch,
            "pitched": bool(pitch),
        })

    results.sort(key=lambda x: x["evaluation"]["score"], reverse=True)

    with open("leads_evaluated.json", "w") as f:
        json.dump(results, f, indent=2)
    log.info("Evaluated leads saved to leads_evaluated.json")

    high = sum(1 for r in results if r["evaluation"]["score"] > 0.8)
    med  = sum(1 for r in results if 0.5 < r["evaluation"]["score"] <= 0.8)
    low  = sum(1 for r in results if r["evaluation"]["score"] <= 0.5)
    log.info(f"Results -> High: {high} | Medium: {med} | Low: {low} | Pitches drafted: {high}")

    return results


DEMO_LEADS = [
    {
        "id": "demo_001",
        "title": "Custom E-commerce Platform with API Integrations",
        "description": (
            "We're a growing fashion brand needing a bespoke e-commerce solution. "
            "We currently use Shopify but have outgrown it. We need custom checkout flows, "
            "ERP integration with Sage, and a headless CMS. Budget is flexible for the right team. "
            "Timeline: 3 months. We value long-term partnership over cheapest quote."
        ),
        "budget": "£5,000 - £10,000",
        "location": "London, UK",
        "category": "Web Development",
        "posted_at": "2 hours ago",
        "raw_url": "https://bark.com/demo/001",
    },
    {
        "id": "demo_002",
        "title": "Simple Logo Design Needed ASAP",
        "description": "Need a quick logo for my new cafe. Something modern and clean. Budget is tight.",
        "budget": "£50 - £150",
        "location": "Manchester, UK",
        "category": "Graphic Design",
        "posted_at": "1 hour ago",
        "raw_url": "https://bark.com/demo/002",
    },
    {
        "id": "demo_003",
        "title": "SaaS MVP Development - PropTech Startup",
        "description": (
            "We're building a property management SaaS for landlords. Need a React frontend, "
            "Django REST API backend, Stripe billing integration, and a tenant portal. "
            "We have wireframes ready and seed funding secured. Looking for a technical partner "
            "who can own the architecture and scale with us post-launch."
        ),
        "budget": "£8,000 - £15,000",
        "location": "Remote",
        "category": "Software Development",
        "posted_at": "30 mins ago",
        "raw_url": "https://bark.com/demo/003",
    },
    {
        "id": "demo_004",
        "title": "WordPress Blog Fix - Plugin Conflict",
        "description": "My Wix site has a plugin conflict and the contact form stopped working. Quick fix needed.",
        "budget": "£100 - £200",
        "location": "Birmingham, UK",
        "category": "WordPress",
        "posted_at": "5 mins ago",
        "raw_url": "https://bark.com/demo/004",
    },
    {
        "id": "demo_005",
        "title": "Redesign our B2B SaaS Dashboard",
        "description": (
            "Our analytics dashboard is 4 years old and customers complain it's confusing. "
            "We need a full UX audit and redesign using our existing React codebase. "
            "We have 2,000 daily active users, so accessibility and performance matter hugely. "
            "We'd love a dev team that has done B2B SaaS work before and can challenge our thinking."
        ),
        "budget": "£3,000 - £7,000",
        "location": "Edinburgh, UK",
        "category": "Web Design",
        "posted_at": "45 mins ago",
        "raw_url": "https://bark.com/demo/005",
    },
]


if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    results = asyncio.run(evaluate_leads(DEMO_LEADS))

    print("\n" + "="*60)
    print("TOP LEADS SUMMARY")
    print("="*60)
    for r in results[:3]:
        e = r["evaluation"]
        print(f"\n> {r['lead']['title']}")
        print(f"  Score: {e['score']:.2f} | Action: {e['recommended_action'].upper()}")
        print(f"  {e['reasoning'][:120]}...")
        if r["pitch"]:
            print(f"\n  PITCH PREVIEW:\n  {r['pitch'][:200]}...")
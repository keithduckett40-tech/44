import asyncio
import httpx
from apify import Actor
from .extract import crawl_site

UA = "Mozilla/5.0 (compatible; WebsiteContactExtractor/0.1; +https://apify.com)"


async def main():
    async with Actor:
        inp = await Actor.get_input() or {}
        urls = [u for u in inp.get("startUrls", []) if isinstance(u, str) and u.strip()]
        urls += [u["url"] for u in inp.get("startUrls", []) if isinstance(u, dict) and u.get("url")]
        max_pages = int(inp.get("maxPagesPerDomain", 6))
        robots = bool(inp.get("respectRobotsTxt", True))
        sem = asyncio.Semaphore(10)
        async with httpx.AsyncClient(follow_redirects=True, timeout=20, headers={"User-Agent": UA}) as client:
            async def one(u):
                async with sem:
                    rec = await crawl_site(client, u, max_pages, robots)
                    await Actor.push_data(rec)
                    # pay-per-event: charge one "website" event per processed site (no-op if not monetized that way)
                    try:
                        await Actor.charge(event_name="website")
                    except Exception:
                        pass
            await asyncio.gather(*(one(u) for u in urls))

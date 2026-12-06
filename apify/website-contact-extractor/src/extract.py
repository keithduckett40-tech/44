"""Pure extraction + crawl logic (no Apify dependency, so it is unit-testable)."""
import re
from urllib.parse import urljoin, urlparse
from urllib import robotparser
from bs4 import BeautifulSoup

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,24}")
PHONE_RE = re.compile(r"(?<![\w/])(?:\+?\d{1,3}[\s.-]?)?(?:\(\d{2,4}\)|\d{2,4})[\s.-]?\d{3,4}[\s.-]?\d{3,4}(?![\w/])")
BAD_EMAIL_SUFFIX = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".css", ".js")
BAD_EMAIL_PARTS = ("example.com", "sentry.io", "wixpress.com", "domain.com", "email.com", "yourname", "@2x")
SOCIAL = {
    "linkedin": ("linkedin.com/company", "linkedin.com/in/"),
    "facebook": ("facebook.com/",),
    "instagram": ("instagram.com/",),
    "x": ("twitter.com/", "x.com/"),
    "youtube": ("youtube.com/",),
    "tiktok": ("tiktok.com/@",),
}
SOCIAL_SKIP = ("/sharer", "/share", "intent/", "/plugins", "/dialog")
PRIORITY_WORDS = ("contact", "about", "team", "impressum", "kontakt", "support", "staff", "location")


def normalize_start(url: str) -> str:
    url = url.strip()
    if not re.match(r"^https?://", url):
        url = "https://" + url
    return url


def clean_emails(found):
    out = set()
    for e in found:
        e = e.strip(".").lower()
        if e.endswith(BAD_EMAIL_SUFFIX) or any(b in e for b in BAD_EMAIL_PARTS):
            continue
        out.add(e)
    return out


def clean_phones(found):
    out = set()
    for p in found:
        digits = re.sub(r"\D", "", p)
        if 9 <= len(digits) <= 15 and len(set(digits)) > 2:
            out.add(re.sub(r"\s+", " ", p.strip()))
    return out


def parse_page(html: str, base_url: str):
    soup = BeautifulSoup(html, "html.parser")
    emails, phones, socials, links = set(), set(), {k: set() for k in SOCIAL}, []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        low = href.lower()
        if low.startswith("mailto:"):
            emails.add(href[7:].split("?")[0])
        elif low.startswith("tel:"):
            phones.add(href[4:])
        else:
            absu = urljoin(base_url, href)
            for k, pats in SOCIAL.items():
                if any(p in absu.lower() for p in pats) and not any(s in absu.lower() for s in SOCIAL_SKIP):
                    socials[k].add(absu.split("?")[0].rstrip("/"))
            links.append((absu, a.get_text(" ", strip=True).lower()))
    for t in soup(["script", "style", "noscript"]):
        t.decompose()
    text = soup.get_text(" ")
    emails |= set(EMAIL_RE.findall(text))
    phones |= set(PHONE_RE.findall(text))
    return clean_emails(emails), clean_phones(phones), socials, links


def pick_next_links(links, domain, seen, limit):
    cands = []
    for url, label in links:
        p = urlparse(url)
        if p.scheme not in ("http", "https") or p.netloc.lower().removeprefix("www.") != domain:
            continue
        url = url.split("#")[0]
        if url in seen:
            continue
        score = sum(w in (p.path.lower() + " " + label) for w in PRIORITY_WORDS)
        if score:
            cands.append((-score, url))
    return [u for _, u in sorted(set(cands))][:limit]


async def crawl_site(client, start_url: str, max_pages: int = 6, respect_robots: bool = True):
    start_url = normalize_start(start_url)
    domain = urlparse(start_url).netloc.lower().removeprefix("www.")
    rec = {"domain": domain, "startUrl": start_url, "emails": set(), "phones": set(),
           **{k: set() for k in SOCIAL}, "pagesVisited": 0, "error": None}
    rp = None
    if respect_robots:
        try:
            r = await client.get(urljoin(start_url, "/robots.txt"))
            if r.status_code == 200:
                rp = robotparser.RobotFileParser()
                rp.parse(r.text.splitlines())
        except Exception:
            rp = None
    queue, seen = [start_url], set()
    while queue and rec["pagesVisited"] < max_pages:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        if rp and not rp.can_fetch("*", url):
            continue
        try:
            r = await client.get(url)
        except Exception as e:  # network error
            if rec["pagesVisited"] == 0:
                rec["error"] = f"{type(e).__name__}: {e}"[:200]
            continue
        if "html" not in r.headers.get("content-type", "html"):
            continue
        rec["pagesVisited"] += 1
        em, ph, so, links = parse_page(r.text, str(r.url))
        rec["emails"] |= em
        rec["phones"] |= ph
        for k in SOCIAL:
            rec[k] |= so[k]
        queue += pick_next_links(links, domain, seen | set(queue), max_pages)
    for k, v in rec.items():
        if isinstance(v, set):
            rec[k] = sorted(v)
    return rec

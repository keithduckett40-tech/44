import asyncio, threading, http.server, functools, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import httpx
from src.extract import parse_page, crawl_site, clean_phones

SITE = {
 "/": '<a href="/contact-us">Contact</a><a href="/blog">Blog</a><a href="https://facebook.com/acmeplumbing">fb</a><a href="https://www.facebook.com/sharer/sharer.php?u=x">share</a><p>Call (936) 555-0142</p>',
 "/contact-us": '<a href="mailto:info@acmeplumbing.com?subject=hi">Email</a><p>sales@acmeplumbing.com</p><img src="logo@2x.png"><a href="tel:+19365550143">x</a><a href="https://www.linkedin.com/company/acme-plumbing/">li</a>',
 "/secret-contact": '<p>hidden@acmeplumbing.com</p>',
 "/robots.txt": 'User-agent: *\nDisallow: /secret',
}

class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = SITE.get(self.path)
        if body is None:
            self.send_response(404); self.end_headers(); return
        self.send_response(200)
        self.send_header("content-type", "text/plain" if self.path.endswith(".txt") else "text/html")
        self.end_headers(); self.wfile.write(body.encode())
    def log_message(self, *a): pass

def test_parse_and_filters():
    em, ph, so, _ = parse_page(SITE["/contact-us"], "http://x/")
    assert em == {"info@acmeplumbing.com", "sales@acmeplumbing.com"}
    assert "+19365550143" in ph
    assert so["linkedin"] == {"https://www.linkedin.com/company/acme-plumbing"}
    assert clean_phones({"2023", "1111111111"}) == set()

def test_crawl_with_robots():
    SITE["/"] += '<a href="/secret-contact">Contact 2</a>'
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/"
    async def go():
        async with httpx.AsyncClient() as c:
            return await crawl_site(c, url, 5, True)
    rec = asyncio.run(go())
    srv.shutdown()
    assert rec["emails"] == ["info@acmeplumbing.com", "sales@acmeplumbing.com"]  # hidden page blocked by robots
    assert "(936) 555-0142" in rec["phones"]
    assert rec["facebook"] == ["https://facebook.com/acmeplumbing"]
    assert rec["pagesVisited"] == 2

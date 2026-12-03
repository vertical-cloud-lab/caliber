# Checks docs/index.html the way GitHub Pages will serve it: headless Chrome loads
# https://vertical-cloud-lab.github.io/caliber/ with every request for that origin answered from docs/,
# so the YouTube players see the real Pages origin and referrer.
#   python docs/static/check_page.py /path/to/axe.min.js [--shots]
# Needs Playwright with Chrome (or Chromium) and axe-core (npm install axe-core). Prints a report;
# --shots also writes docs/static/screenshots/.
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

DOCS = Path("docs")
ORIGIN = "https://vertical-cloud-lab.github.io/caliber/"
AXE = Path(sys.argv[1]).read_text()
SHOTS = "--shots" in sys.argv
html = (DOCS / "index.html").read_text(encoding="utf-8")
TYPES = {".html": "text/html; charset=utf-8", ".png": "image/png", ".jpg": "image/jpeg", ".md": "text/markdown"}

# 1. Text rules and local references
print("em/en dashes:", html.count("—") + html.count("–") + html.count("&mdash;") + html.count("&ndash;"))
refs = set(re.findall(r'(?:src|href|poster)="([^"]+)"', html))
local = sorted(r for r in refs if not re.match(r"(?:[a-z]+:|#|//)", r))
missing = [r for r in local if not (DOCS / r.split("#")[0].split("?")[0]).exists()]
print(f"local references: {len(local)}, missing: {missing}")
anchors = set(re.findall(r'id="([^"]+)"', html))
print("broken #anchors:", [r for r in refs if r.startswith("#") and r[1:] not in anchors])

# 2. External links (GET, following redirects)
bad = []
external = sorted(r.replace("&amp;", "&") for r in refs if r.startswith("http") and "youtube.com/embed/" not in r)
for url in external:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) link-check"})
    try:
        code = urllib.request.urlopen(req, timeout=30).status
    except urllib.error.HTTPError as e:
        code = e.code
    except Exception as e:
        code = type(e).__name__
    if code != 200:
        bad.append((code, url))
print(f"external links: {len(external)}, not 200: {bad}")


def serve(route):
    path = route.request.url[len(ORIGIN):].split("#")[0].split("?")[0] or "index.html"
    f = DOCS / path
    if f.is_file():
        route.fulfill(status=200, body=f.read_bytes(), content_type=TYPES.get(f.suffix, "application/octet-stream"))
    else:
        route.fulfill(status=404, body="not found")


LINES_JS = """(sels) => {
  const out = {};
  for (const sel of sels) {
    let worst = 0, text = '';
    document.querySelectorAll(sel).forEach(el => {
      const cs = getComputedStyle(el);
      let n;
      if (cs.display === 'inline') {
        const tops = new Set([...el.getClientRects()].map(r => Math.round(r.top)));
        n = tops.size;
      } else {
        const lh = parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.55;
        n = Math.round((el.getBoundingClientRect().height - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom)) / lh);
      }
      if (n > worst) { worst = n; text = el.textContent.trim().slice(0, 70); }
    });
    out[sel] = [worst, text];
  }
  return out;
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)

    # 3. Layout, images, console and requests at each width; standalone lines; alignment; axe
    for width in [320, 360, 390, 414, 768, 1024, 1280, 1440, 1920]:
        ctx = browser.new_context(viewport={"width": width, "height": 900}, device_scale_factor=1)
        page = ctx.new_page()
        page.route(ORIGIN + "**", serve)
        errors, failed = [], []
        page.on("console", lambda m: errors.append(m.text[:120]) if m.type == "error" else None)
        page.on("requestfailed", lambda r: failed.append(r.url[:90]) if "youtube" not in r.url and "google" not in r.url and "ytimg" not in r.url else None)
        page.goto(ORIGIN, wait_until="load")
        for y in range(0, page.evaluate("document.body.scrollHeight"), 700):
            page.evaluate(f"window.scrollTo(0, {y})")
            time.sleep(0.05)
        time.sleep(1)
        layout = page.evaluate("""() => {
          const w = document.documentElement.clientWidth;
          const wide = [...document.querySelectorAll('body *')].filter(e => {
            const r = e.getBoundingClientRect();
            return r.width && r.right > w + 1 && !e.closest('.tablewrap') && !e.closest('pre');
          }).map(e => e.tagName + '.' + e.className).slice(0, 5);
          const imgs = [...document.images].filter(i => !i.complete || !i.naturalWidth).map(i => i.src);
          const aligned = [...document.querySelectorAll('p, li, figcaption, td, summary')]
            .filter(e => !e.closest('.hero') && ['center', 'justify'].includes(getComputedStyle(e).textAlign))
            .map(e => e.tagName + ': ' + e.textContent.trim().slice(0, 40));
          return {scroll: document.documentElement.scrollWidth - w, wide, imgs, aligned};
        }""")
        print(f"\n{width}px: sideways overflow {layout['scroll']} px, overflowing {layout['wide']}, broken images {layout['imgs']},"
              f" centered or justified text {layout['aligned']}, console errors {errors}, failed requests {failed}")
        if width in (390, 1280, 1440):
            lines = page.evaluate(LINES_JS, [".title", ".tagline", ".authors", ".teaser .subtitle", ".teaser .credit", ".stat span", ".note", "figcaption b", "h2", "h3"])
            print("  most lines per standalone element:", json.dumps(lines))
            page.add_script_tag(content=AXE)
            res = page.evaluate("""async () => {
              const r = await axe.run(document, {runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa', 'best-practice']}});
              return {violations: r.violations.map(v => [v.id, v.impact, v.nodes.length, v.nodes.slice(0, 2).map(n => n.target.join(' '))]),
                      passes: r.passes.length, incomplete: r.incomplete.map(v => [v.id, v.nodes.length])};
            }""")
            print(f"  axe-core: {len(res['violations'])} violations {res['violations']}; {res['passes']} rules passed; needs review: {res['incomplete']}")
        if SHOTS and width in (390, 1280):
            out = DOCS / "static" / "screenshots"
            out.mkdir(exist_ok=True)
            name = "phone" if width == 390 else "desktop"
            page.evaluate("window.scrollTo(0, 0)")
            time.sleep(0.5)
            page.set_viewport_size({"width": width, "height": 844 if width == 390 else 800})
            page.screenshot(path=f"/tmp/{name}.png")
            Image.open(f"/tmp/{name}.png").convert("RGB").save(out / f"{name}.jpg", quality=82)
            page.screenshot(path=f"/tmp/{name}_full.png", full_page=True)
            im = Image.open(f"/tmp/{name}_full.png").convert("RGB")
            scale = 640 / im.width if width == 1280 else 1
            im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS).save(out / f"{name}_full.jpg", quality=70)
        ctx.close()

    # 4. YouTube: every player loads from the Pages origin, and what happens on pressing play
    ctx = browser.new_context(viewport={"width": 1280, "height": 900})
    page = ctx.new_page()
    page.route(ORIGIN + "**", serve)
    page.goto(ORIGIN, wait_until="load")
    for i in range(page.locator("iframe").count()):
        frame_el = page.locator("iframe").nth(i)
        frame_el.scroll_into_view_if_needed()
        src = frame_el.get_attribute("src").split("?")[0]
        for _ in range(40):
            frame = frame_el.element_handle().content_frame()
            play = frame.locator('button[aria-label="Play video"], .ytp-large-play-button') if frame else None
            if play and play.count():
                break
            time.sleep(0.5)
        seen = frame.evaluate("() => ({referrer: document.referrer, parent: location.ancestorOrigins[0], title: document.title})")
        error = frame.locator(".ytp-error").count()
        buttons = play.count()
        played = None
        if buttons:
            play.first.click()
            time.sleep(8)
            played = frame.evaluate("""() => {
              const v = document.querySelector('video');
              return {currentTime: v ? Math.round(v.currentTime * 10) / 10 : null, paused: v ? v.paused : null,
                      text: document.body.innerText.replace(/\\n/g, ' | ').slice(0, 120)};
            }""")
        print(f"\n{src}\n  player sees: {seen}; play buttons {buttons}; error overlay {error}\n  after pressing play: {played}")
    browser.close()

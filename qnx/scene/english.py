"""Build the English companion to the static AXIA demo, including offline packages."""
import json
import re
import sys
from pathlib import Path

LOCALE = Path(__file__).with_name("en")
PAGES = ("casos", "iphone", "audio")


def catalog(page):
    return json.loads((LOCALE / f"{page}.json").read_text(encoding="utf-8"))


def translate(page, source):
    labels = catalog("common") | catalog(page)
    labels.update({'lang="es"': 'lang="en"', "'es-MX'": "'en-US'"})
    # Only replace original phrases, longest first. Never translate a replacement.
    tokens = re.compile("|".join(map(re.escape, sorted(labels, key=len, reverse=True))))
    if page == "casos":
        # The vendor bundle, audio clips and reference bank are binary or generated data.
        start = source.index("/* Three.js")
        end = source.index("const $=id=>", start)
        app = source[:start] + "/*payload*/" + source[end:]
        text = tokens.sub(lambda m: labels[m[0]], app)
        text = text.replace("/*payload*/", source[start:end])
        methods = (LOCALE / "methods.html").read_text(encoding="utf-8")
        text = text.replace("</main>", "</main>" + methods, 1)
        text = text.replace("AXIA</div>", 'AXIA<button id="show-methods" aria-haspopup="dialog" '
                            'onclick="document.getElementById(\'methods\').showModal()">'
                            '<span>Camera + LiDAR</span><span>Methods</span></button></div>', 1)
    else:
        text = tokens.sub(lambda m: labels[m[0]], source)
        styles = (LOCALE / "inspection.css").read_text(encoding="utf-8")
        text = text.replace("</style>", styles + "</style>", 1)
        brand = '<header><b><svg aria-hidden="true" viewBox="0 0 38 34"><path d="M1 31 15 4a5 5 0 0 1 9 0l13 27H26L19 15l-7 16zm15 0 4-8 4 8z"/></svg>AXIA</b>'
        text = re.sub(r"<header><b>.*?</b>", brand, text, count=1)
    if 'lang="en"' not in text:
        raise ValueError(f"Expected the Spanish source for {page}")
    return text


def switch(page, english):
    path = ("../" if english else "en/") + page + ".html"
    lang, name = ("es", "Español") if english else ("en", "English")
    return f'<a href="{path}" hreflang="{lang}" lang="{lang}" aria-label="{name}">{lang.upper()}</a>'


def language_link(page, text, english):
    link = switch(page, english)
    anchor = '<div class="links">' if page == "casos" else "</header>"
    if anchor not in text:
        raise ValueError(f"Missing language switch location on {page}")
    return text.replace(anchor, anchor + link if page == "casos" else link + anchor, 1)


def build(root):
    out = root / "en"
    out.mkdir(exist_ok=True)
    for page in PAGES:
        path = root / f"{page}.html"
        original = path.read_text(encoding="utf-8")
        # Also support repeating this step on an existing workshop bundle.
        original = original.replace(switch(page, False), "")
        english = language_link(page, translate(page, original), True)
        (out / path.name).write_text(english, encoding="utf-8")
        path.write_text(language_link(page, original, False), encoding="utf-8")
    for folder in (root, out):
        (folder / "index.html").write_bytes((folder / "casos.html").read_bytes())
    config = root / "vercel.json"
    routes = json.loads(config.read_text())
    for page in PAGES:
        rewrite = {"source": f"/en/{page}", "destination": f"/en/{page}.html"}
        if rewrite not in routes["rewrites"]:
            routes["rewrites"].append(rewrite)
    redirect = {"source": "/en", "destination": "/en/casos", "permanent": False}
    if redirect not in routes.setdefault("redirects", []):
        routes["redirects"].append(redirect)
    config.write_text(json.dumps(routes, indent=2) + "\n")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "dist/demo"))

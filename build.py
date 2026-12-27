"""Build the security-review.net website into ``dist/`` (standard library only).

Templates are HTML files where a translated text is written once, both languages side by side:
``[[English text||Texte français]]``. ``{{name}}`` inserts a value of :func:`page_values`.
The build fails on a leftover marker, a broken internal link, an external resource or an email
address in clear.
"""

import html
import json
import re
import shutil
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
SOURCE = ROOT / "src"
SITE_URL = "https://security-review.net"
DOCS_URL = "https://docs.security-review.net"
LANGUAGES = {"en": "", "fr": "/fr"}  # language -> URL prefix

PAIR = re.compile(r"\[\[(.*?)\|\|(.*?)\]\]", re.DOTALL)
VALUE = re.compile(r"\{\{(\w+)\}\}")
META = re.compile(r"\A<!--\s*title: (?P<title>.*?)\n\s*description: (?P<description>.*?)\s*-->\n", re.DOTALL)
LINK = re.compile(r'(?:href|src|srcset)="([^"]*)"')
RESOURCE = re.compile(r'<(?:script|img|source|iframe)[^>]*(?:src|srcset)="https?:|rel="stylesheet" href="https?:')


EMAIL = re.compile(r"mailto:|[\w.+-]+@security-review\.net")


class BuildError(Exception):
    """The site cannot be published as it is."""


def translate(text: str, lang: str) -> str:
    """Keep one language of each translated text."""

    def pick(match: re.Match[str]) -> str:
        if lang == "en":
            return match[1]
        # French typography: no line break before a double punctuation mark
        return re.sub(r" (?=[:;?!»%])|(?<=«) ", "\u00a0", match[2])

    return PAIR.sub(pick, text)


def fill(text: str, values: dict[str, str]) -> str:
    """Insert the named values, some of which hold other values."""
    for _ in range(3):
        text = VALUE.sub(lambda match: values[match[1]], text)
    return text


def integration_cards(catalog: dict) -> tuple[str, str]:
    """Return the filter buttons and the cards of the integrations page."""
    buttons, cards = [], []
    for category in catalog["categories"]:
        key, name = category["id"], category["name"]
        buttons.append(f'<button type="button" data-filter="{key}" aria-pressed="false">{name}</button>')
        for item in category["items"]:
            link = f'<a href="{item["url"]}">{item["link"]}</a>' if "url" in item else ""
            cards.append(
                f'<li data-category="{key}">'
                f"<h2>{html.escape(item['name'])}</h2><p>{item['text']}</p>{link}"
                f'<span class="tag tag-{key}">{name}</span></li>'
            )
    return "\n".join(buttons), "\n".join(cards)


def page_values(site: dict, lang: str, path: str) -> dict[str, str]:
    """Return the values a template can insert."""
    base = LANGUAGES[lang]
    docs = DOCS_URL + base
    catalog = json.loads((SOURCE / "integrations.json").read_text(encoding="utf-8"))
    buttons, cards = integration_cards(catalog)
    news = "\n".join(f"<li><strong>{item['version']}</strong><span>{item['text']}</span></li>" for item in site["news"])
    return {
        "lang": lang,
        "base": base,
        "docs": docs,
        "repo": site["repository"],
        "vscode": site["vscode"],
        "intellij": site["intellij"],
        "version": site["version"],
        "url": f"{SITE_URL}{base}{path}",
        "url_en": f"{SITE_URL}{path}",
        "url_fr": f"{SITE_URL}/fr{path}",
        "site": SITE_URL,
        "other_url": f"{'/fr' if lang == 'en' else ''}{path}",
        "news": news,
        "integration_filters": buttons,
        "integration_cards": cards,
        "integration_count": str(sum(len(c["items"]) for c in catalog["categories"])),
    }


def check(output: Path) -> None:
    """Fail on a leftover marker, a broken internal link or an external resource."""
    problems = []
    for page in sorted(output.rglob("*.html")):
        text, name = page.read_text(encoding="utf-8"), page.relative_to(output)
        problems += [f"{name}: leftover {mark}" for mark in ("[[", "||", "]]", "{{") if mark in text]
        if RESOURCE.search(text):
            problems.append(f"{name}: resource loaded from another site")
        ids = set(re.findall(r'id="([^"]+)"', text))
        for link in LINK.findall(text):
            target, _, anchor = link.partition("#")
            if target.startswith("/"):
                file = output / target.lstrip("/")
                if not (file / "index.html" if target.endswith("/") else file).is_file():
                    problems.append(f"{name}: broken link {link}")
                elif anchor and f'id="{anchor}"' not in (file / "index.html").read_text(encoding="utf-8"):
                    problems.append(f"{name}: unknown anchor {link}")
            elif not target and anchor not in ids:
                problems.append(f"{name}: unknown anchor {link}")
        if EMAIL.search(text):
            problems.append(f"{name}: email address readable by spam robots")
    if problems:
        raise BuildError("\n".join(problems))


def security_txt(repository: str) -> str:
    """Return the file that tells how to report a vulnerability (RFC 9116), valid for a year."""
    expires = datetime.now(UTC).replace(microsecond=0) + timedelta(days=364)
    return (
        f"Contact: {repository}/security/advisories/new\n"
        f"Expires: {expires:%Y-%m-%dT%H:%M:%SZ}\n"
        "Preferred-Languages: en, fr\n"
        f"Canonical: {SITE_URL}/.well-known/security.txt\n"
        f"Policy: {repository}/security/policy\n"
    )


def build(output: Path) -> list[str]:
    """Build every page in every language and return their URLs."""
    site = json.loads((SOURCE / "site.json").read_text(encoding="utf-8"))
    layout = (SOURCE / "layout.html").read_text(encoding="utf-8")
    shutil.rmtree(output, ignore_errors=True)
    shutil.copytree(SOURCE / "static", output)
    urls = []
    for template in sorted((SOURCE / "pages").glob("*.html")):
        source = template.read_text(encoding="utf-8")
        meta = META.match(source)
        if not meta:
            raise BuildError(f"{template.name}: title and description comment missing")
        path = {"index": "/", "404": "/404.html"}.get(template.stem, f"/{template.stem}/")
        for lang, base in LANGUAGES.items():
            values = page_values(site, lang, path) | meta.groupdict()
            values |= {"content": source[meta.end() :], "page": template.stem}
            file = output / f"{base}{path}".lstrip("/")
            file = file if path.endswith(".html") else file / "index.html"
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(translate(fill(layout, values), lang), encoding="utf-8")
            if template.stem != "404":
                urls.append(values["url"])
    entries = "".join(f"<url><loc>{url}</loc></url>" for url in urls)
    (output / "sitemap.xml").write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{entries}</urlset>\n',
        encoding="utf-8",
    )
    (output / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (output / ".well-known").mkdir()
    (output / ".well-known" / "security.txt").write_text(security_txt(site["repository"]), encoding="utf-8")
    check(output)
    return urls


if __name__ == "__main__":
    try:
        print("\n".join(build(ROOT / "dist")))
    except BuildError as error:
        sys.exit(f"Build failed:\n{error}")

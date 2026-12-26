import hashlib
import re
from dataclasses import dataclass
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup


@dataclass
class DiscoveredItem:
    title: str
    url: str
    summary_text: str
    published_hint: str | None = None


def normalize_html_to_text(html: str) -> tuple[str, str]:
    """Extract clean readable text and page title from HTML."""
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    for tag in soup(["script", "style", "noscript", "svg", "iframe", "nav", "footer"]):
        tag.decompose()
    text = soup.get_text("\n", strip=True)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return title[:280], text


def compute_text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def discover_rss_links(html: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "lxml")
    feeds: list[str] = []
    for link in soup.find_all("link", rel=True):
        ltype = (link.get("type") or "").lower()
        if "rss+xml" in ltype or "atom+xml" in ltype:
            href = link.get("href")
            if href:
                feeds.append(urljoin(base_url, href))
    return list(dict.fromkeys(feeds))


def parse_rss_or_atom(xml_text: str) -> list[DiscoveredItem]:
    items: list[DiscoveredItem] = []
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return items

    # RSS 2.0 <item>
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        desc_raw = item.findtext("description") or ""
        pub = (item.findtext("pubDate") or "").strip() or None
        _t, clean_desc = normalize_html_to_text(desc_raw)
        if title and link:
            items.append(DiscoveredItem(title=title, url=link, summary_text=f"{title}\n{clean_desc}", published_hint=pub))

    # Atom <entry>
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//a:entry", ns):
        title = (entry.findtext("a:title", default="", namespaces=ns) or "").strip()
        link_el = entry.find("a:link", ns)
        link = (link_el.get("href") if link_el is not None else "") or ""
        summary_raw = entry.findtext("a:summary", default="", namespaces=ns) or entry.findtext(
            "a:content", default="", namespaces=ns
        ) or ""
        pub = (entry.findtext("a:updated", default="", namespaces=ns) or "").strip() or None
        _t, clean_desc = normalize_html_to_text(summary_raw)
        if title and link:
            items.append(DiscoveredItem(title=title, url=link, summary_text=f"{title}\n{clean_desc}", published_hint=pub))

    return items


def parse_sitemap(xml_text: str, filter_keywords: tuple[str, ...] = ("competition", "hackathon", "event", "news", "olympiad", "challenge", "award")) -> list[str]:
    urls: list[str] = []
    try:
        root = ET.fromstring(xml_text.strip())
    except ET.ParseError:
        return urls
    for loc in root.iter():
        if loc.tag.endswith("loc") and loc.text:
            u = loc.text.strip()
            if any(k in u.lower() for k in filter_keywords):
                urls.append(u)
    return urls[:50]

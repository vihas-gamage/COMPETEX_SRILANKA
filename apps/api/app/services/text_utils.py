import re
import unicodedata
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse


def normalize_title(title: str) -> str:
    text = unicodedata.normalize("NFKC", title).lower().strip()
    text = re.sub(r"[^a-z0-9\u0d80-\u0dff\u0b80-\u0bff\s]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def slugify(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    norm = re.sub(r"[^a-zA-Z0-9]+", "-", norm.lower()).strip("-")
    return norm[:160] or "item"


def canonicalize_url(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(url.strip())
    if not parsed.netloc:
        return url.strip()
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = re.sub(r"/+$", "", parsed.path) or ""
    # Strip common tracking params (utm_*, fbclid, gclid)
    filtered_q = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not k.lower().startswith("utm_") and k.lower() not in {"fbclid", "gclid", "ref"}
    ]
    query = urlencode(sorted(filtered_q))
    return urlunparse(("https", host, path, "", query, ""))

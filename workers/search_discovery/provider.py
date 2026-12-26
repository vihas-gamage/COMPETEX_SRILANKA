from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx
from app.core.config import get_settings

SRI_LANKA_DISCOVERY_QUERIES = [
    # English
    "Sri Lanka competitions 2026 2027 registration",
    "University hackathon Sri Lanka 2027",
    "Inter-university robotics AI CTF Sri Lanka",
    "School olympiad mathematics science coding Sri Lanka",
    "Photography short film design competition Sri Lanka",
    "Business plan startup innovation challenge Sri Lanka",
    # Sinhala
    "ශ්‍රී ලංකා පාසල් තරඟාවලිය 2026 2027",
    "විශ්වවිද්‍යාල හැකැටෝන් තරගය ශ්‍රී ලංකාව",
    # Tamil
    "இலங்கை பாடசாலை போட்டி 2026 2027",
    "இலங்கை பல்கலைக்கழக ஹேக்கத்தான் போட்டி",
]


@dataclass
class SearchHit:
    title: str
    url: str
    snippet: str
    query: str


class SearchDiscoveryProvider(ABC):
    name: str = "base"
    enabled: bool = False

    @abstractmethod
    async def search(self, query: str, count: int = 10) -> list[SearchHit]:
        raise NotImplementedError


class DisabledSearchProvider(SearchDiscoveryProvider):
    name = "disabled"
    enabled = False

    async def search(self, query: str, count: int = 10) -> list[SearchHit]:
        return []


class BraveSearchProvider(SearchDiscoveryProvider):
    name = "brave"
    enabled = True

    def __init__(self, api_key: str):
        self.api_key = api_key

    async def search(self, query: str, count: int = 10) -> list[SearchHit]:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.get(
                "https://api.search.brave.com/res/v1/web/search",
                headers={"X-Subscription-Token": self.api_key, "Accept": "application/json"},
                params={"q": query, "count": min(count, 20), "country": "LK"},
            )
            if resp.status_code != 200:
                return []
            data = resp.json()
            results = data.get("web", {}).get("results", [])
            return [
                SearchHit(
                    title=r.get("title", ""),
                    url=r.get("url", ""),
                    snippet=r.get("description", ""),
                    query=query,
                )
                for r in results
                if r.get("url")
            ]


def get_search_provider() -> SearchDiscoveryProvider:
    settings = get_settings()
    if settings.search_provider == "brave" and settings.brave_search_api_key:
        return BraveSearchProvider(settings.brave_search_api_key)
    return DisabledSearchProvider()

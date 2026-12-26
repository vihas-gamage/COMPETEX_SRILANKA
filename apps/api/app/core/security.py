import ipaddress
import secrets
import socket
from urllib.parse import urlparse

from app.core.config import get_settings
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

_ph = PasswordHasher(time_cost=2, memory_cost=65536, parallelism=2)

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "ip6-localhost",
    "metadata.google.internal",
    "metadata",
}


class SSRFBlockedError(ValueError):
    """Raised when a URL resolves to a forbidden or non-public network target."""


def hash_password(password: str) -> str:
    return _ph.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _ph.verify(password_hash, password)
    except VerifyMismatchError:
        return False


def _serializer(salt: str) -> URLSafeTimedSerializer:
    settings = get_settings()
    return URLSafeTimedSerializer(settings.secret_key, salt=salt)


def create_session_token(user_id: str) -> str:
    return _serializer("competex-session").dumps({"uid": user_id})


def verify_session_token(token: str, max_age: int | None = None) -> str | None:
    settings = get_settings()
    age = max_age if max_age is not None else settings.session_max_age_seconds
    try:
        data = _serializer("competex-session").loads(token, max_age=age)
        return str(data["uid"])
    except (BadSignature, SignatureExpired, KeyError):
        return None


def create_signed_token(payload: dict, salt: str) -> str:
    return _serializer(salt).dumps(payload)


def verify_signed_token(token: str, salt: str, max_age: int = 3600) -> dict | None:
    try:
        data = _serializer(salt).loads(token, max_age=max_age)
        return data if isinstance(data, dict) else None
    except (BadSignature, SignatureExpired):
        return None


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_public_url(url: str, resolve_dns: bool = True) -> str:
    """
    Validate URL scheme and block private, loopback, link-local, metadata, and non-HTTP(S) targets.
    Used on initial URLs AND every redirect hop.
    """
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https"):
        raise SSRFBlockedError(f"Unsupported URL scheme: {parsed.scheme!r}")
    if not parsed.hostname:
        raise SSRFBlockedError("URL missing hostname")

    host = parsed.hostname.lower().rstrip(".")
    if host in BLOCKED_HOSTNAMES or host.endswith(".local") or host.endswith(".internal"):
        raise SSRFBlockedError(f"Blocked internal hostname: {host}")

    # Direct IP literal check
    is_ip_literal = False
    try:
        ipaddress.ip_address(host)
        is_ip_literal = True
    except ValueError:
        is_ip_literal = False

    if is_ip_literal:
        if _is_forbidden_ip(host):
            raise SSRFBlockedError(f"Blocked non-public IP address: {host}")
        return url.strip()

    if resolve_dns:
        try:
            addr_info = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80))
        except socket.gaierror as exc:
            raise SSRFBlockedError(f"Unable to resolve hostname {host}: {exc}") from exc

        if not addr_info:
            raise SSRFBlockedError(f"No DNS records returned for {host}")

        for _family, _type, _proto, _canon, sockaddr in addr_info:
            ip_str = sockaddr[0]
            if _is_forbidden_ip(ip_str):
                raise SSRFBlockedError(f"Hostname {host} resolved to forbidden IP {ip_str}")

    return url.strip()

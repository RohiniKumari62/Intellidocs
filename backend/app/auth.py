import hashlib
import logging
import threading
import time
from dataclasses import dataclass

import httpx
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

log = logging.getLogger("intellidocs")
_bearer = HTTPBearer(auto_error=False)
_http = httpx.Client(timeout=10)
_CACHE_SECONDS = 60
_cache: dict[str, tuple[float, "User"]] = {}
_lock = threading.Lock()


@dataclass(frozen=True)
class User:
    id: str
    email: str | None = None
    guest: bool = False


def _ask_supabase(token: str) -> User | None:
    try:
        response = _http.get(
            f"{settings.supabase_url.rstrip('/')}/auth/v1/user",
            headers={"Authorization": f"Bearer {token}", "apikey": settings.supabase_publishable_key},
        )
    except httpx.HTTPError as error:
        log.warning("Supabase could not be reached: %s", type(error).__name__)
        raise HTTPException(503, "The sign-in service isn't responding. Try again in a moment.")
    if response.status_code >= 500 or response.status_code == 429:
        raise HTTPException(503, "The sign-in service isn't responding. Try again in a moment.")
    if response.status_code != 200:
        return None
    data = response.json()
    return User(id=data["id"], email=data.get("email"), guest=bool(data.get("is_anonymous")))


def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> User:
    """Check the token with Supabase, remembering the result for a minute to keep pages fast."""
    if not credentials:
        raise HTTPException(401, "Sign in to continue.")
    key = hashlib.sha256(credentials.credentials.encode()).hexdigest()
    now = time.monotonic()
    with _lock:
        found = _cache.get(key)
    if found and found[0] > now:
        return found[1]
    user = _ask_supabase(credentials.credentials)
    if not user:
        raise HTTPException(401, "Your session has ended. Sign in again.")
    with _lock:
        for old in [k for k, (expires, _) in _cache.items() if expires <= now]:
            del _cache[old]
        _cache[key] = (now + _CACHE_SECONDS, user)
    return user

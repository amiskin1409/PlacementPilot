"""Optional live job import from licensed aggregators or employer job boards.

LinkedIn and Naukri do not expose a public jobs API and their terms forbid
scraping, so this module only talks to providers that permit it:
- Greenhouse Job Board API (unauthenticated public GET for approved boards)
- Adzuna (requires JOBS_APP_ID and JOBS_API_KEY)
- JSearch via RapidAPI (requires JOBS_API_KEY)
- Jooble (requires JOBS_API_KEY)

Without configuration, the curated dataset and manual imports are used.
"""
from __future__ import annotations

import html
import os
import re
from urllib.parse import quote

import httpx

from . import opportunities
from .catalog import skills_in


def config() -> dict:
    provider = (os.getenv("JOBS_PROVIDER") or "").strip().lower()
    key = os.getenv("JOBS_API_KEY") or os.getenv("JOBS_APP_KEY") or ""
    app_id = os.getenv("JOBS_APP_ID") or ""
    country = (os.getenv("JOBS_COUNTRY") or "in").strip().lower() or "in"
    try:
        ttl_hours = max(1, int(os.getenv("JOBS_TTL_HOURS") or "6"))
    except ValueError:
        ttl_hours = 6
    greenhouse_board = (
        os.getenv("JOBS_GREENHOUSE_BOARD")
        or os.getenv("JOBS_BOARD_TOKEN")
        or ""
    ).strip()
    greenhouse_company = (os.getenv("JOBS_GREENHOUSE_COMPANY") or "").strip()
    enabled = (
        (provider == "greenhouse" and bool(greenhouse_board))
        or (provider == "adzuna" and bool(key and app_id))
        or (provider in ("jsearch", "jooble") and bool(key))
    )
    return {
        "provider": provider,
        "key": key,
        "app_id": app_id,
        "country": country,
        "ttl_hours": ttl_hours,
        "greenhouse_board": greenhouse_board,
        "greenhouse_company": greenhouse_company,
        "enabled": enabled,
    }


def status() -> dict:
    cfg = config()
    return {
        "enabled": cfg["enabled"],
        "provider": cfg["provider"] or None,
        "ttl_hours": cfg["ttl_hours"],
        "board": cfg["greenhouse_board"] or None,
    }


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:40]


def _clean_html(value: str) -> str:
    text = html.unescape(str(value or ""))
    text = re.sub(r"<(?:br\b[^>]*|/(?:p|li|div|h[1-6]))>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())


def _salary(low, high) -> str:
    if not low and not high:
        return "Not disclosed"
    if low and high:
        return f"{int(low)}–{int(high)}"
    return str(int(low or high))


def _infer_work_mode(title: str, location: str, description: str, explicit_remote: bool = False) -> str:
    if explicit_remote:
        return "Remote"
    combined = f"{title} {location} {description[:400]}".casefold()
    if any(token in combined for token in ("remote", "work from home", "wfh", "anywhere in india")):
        return "Remote"
    if "hybrid" in combined:
        return "Hybrid"
    if any(token in combined for token in ("on-site", "onsite", "in-office", "in office")):
        return "On-site"
    return "Not specified"


def _normalize(
    provider: str,
    item: dict,
    role_id: str,
    *,
    board: str = "",
    company_override: str = "",
) -> dict | None:
    if not isinstance(item, dict):
        return None
    explicit_remote = False
    verified = False

    if provider == "greenhouse":
        title = str(item.get("title") or "").strip()
        company = (
            company_override
            or str(item.get("company_name") or "").strip()
            or board.replace("-", " ").replace("_", " ").strip().title()
            or "Employer"
        )
        loc_obj = item.get("location")
        location = (loc_obj.get("name") if isinstance(loc_obj, dict) else str(loc_obj or "")) or "Not specified"
        description = _clean_html(item.get("content") or item.get("description") or "")
        url = str(item.get("absolute_url") or "").strip()
        posted = str(item.get("updated_at") or item.get("first_published") or "")[:10]
        salary = "Not disclosed"
        job_id = str(item.get("id") or "")
        source = f"Greenhouse ({company})"
        verified = True
    elif provider == "adzuna":
        title = str(item.get("title") or "").strip()
        company = ((item.get("company") or {}).get("display_name") or "Company").strip()
        location = ((item.get("location") or {}).get("display_name") or "India").strip()
        description = _clean_html(item.get("description") or "")
        url = str(item.get("redirect_url") or "").strip()
        posted = str(item.get("created") or "")[:10]
        salary = _salary(item.get("salary_min"), item.get("salary_max"))
        job_id = str(item.get("id") or "")
        source = "Adzuna (live)"
    elif provider == "jsearch":
        title = str(item.get("job_title") or "").strip()
        company = str(item.get("employer_name") or "Company").strip()
        location = ", ".join(
            filter(None, [item.get("job_city"), item.get("job_state"), item.get("job_country")])
        ) or "India"
        description = _clean_html(item.get("job_description") or "")
        url = str(item.get("job_apply_link") or "").strip()
        posted = str(item.get("job_posted_at_datetime_utc") or "")[:10]
        salary = _salary(item.get("job_min_salary"), item.get("job_max_salary"))
        job_id = str(item.get("job_id") or "")
        explicit_remote = bool(item.get("job_is_remote"))
        source = "JSearch (live)"
    else:  # jooble
        title = str(item.get("title") or "").strip()
        company = str(item.get("company") or "Company").strip()
        location = str(item.get("location") or "India").strip()
        description = _clean_html(item.get("snippet") or "")
        url = str(item.get("link") or "").strip()
        posted = str(item.get("updated") or "")[:10]
        salary = str(item.get("salary") or "Not disclosed")
        job_id = str(item.get("id") or _slug(f"{company}-{title}-{location}"))
        source = "Jooble (live)"

    clean_url = opportunities.canonical_url(url)
    if not title or not clean_url:
        return None

    location = opportunities.normalize_location(location)
    mode = _infer_work_mode(title, location, description, explicit_remote=explicit_remote)
    haystack = f"{title} {description}"
    skills = skills_in(haystack)[:12]
    prefix = f"{provider}-{board}" if provider == "greenhouse" and board else provider
    external_id = job_id or _slug(f"{company}-{title}-{location}")

    return {
        "id": f"live-{prefix}-{external_id}"[:120],
        "external_id": external_id[:120],
        "provider": provider,
        "company": company[:160],
        "title": title[:160],
        "role": title[:160],
        "role_id": role_id,
        "location": location[:160],
        "mode": mode,
        "experience": "Not specified",
        "salary": salary[:80],
        "posted": posted or "",
        "skills": skills,
        "description": description[:4000],
        "apply_url": clean_url,
        "source": source[:120],
        "status": item.get("status") if item.get("status") in ("closed", "expired", "withdrawn") else "open",
        "deadline": item.get("deadline") or item.get("job_offer_expiration_datetime_utc"),
        "verified": verified,
        "verification": "provider",
        "live": True,
    }


class JobProviderError(Exception):
    """External job listings could not be retrieved."""

    def __init__(
        self,
        message: str = "Live job provider unavailable.",
        *,
        code: str = "provider_unavailable",
        status_code: int = 503,
        retry_after: int | None = None,
    ):
        super().__init__(message)
        self.code = code
        self.status_code = status_code
        self.retry_after = retry_after


def _handle_http_status(response: httpx.Response, provider: str) -> None:
    if response.status_code == 429:
        retry_raw = response.headers.get("Retry-After")
        retry_after = int(retry_raw) if retry_raw and retry_raw.isdigit() else None
        raise JobProviderError(
            f"{provider.title()} quota or rate limit reached. Cached and curated listings remain available.",
            code="quota_exhausted",
            status_code=429,
            retry_after=retry_after,
        )
    if response.status_code in (401, 403):
        raise JobProviderError(
            f"{provider.title()} rejected the configured credentials.",
            code="auth_error",
            status_code=502,
        )
    response.raise_for_status()


def _parse_json(response: httpx.Response) -> dict:
    try:
        payload = response.json()
    except ValueError as exc:
        raise JobProviderError(
            "Live job provider returned malformed JSON.",
            code="invalid_response",
            status_code=502,
        ) from exc
    if not isinstance(payload, dict):
        raise JobProviderError(
            "Live job provider returned an unexpected payload shape.",
            code="invalid_response",
            status_code=502,
        )
    return payload


def fetch(role: str, role_id: str, location: str = "", limit: int = 20) -> list[dict]:
    cfg = config()
    if not cfg["enabled"]:
        return []
    provider = cfg["provider"]
    jobs: list[dict] = []

    try:
        if provider == "greenhouse":
            boards = [b.strip() for b in cfg["greenhouse_board"].split(",") if b.strip()]
            for board in boards:
                safe_board = quote(board, safe="")
                response = httpx.get(
                    f"https://boards-api.greenhouse.io/v1/boards/{safe_board}/jobs",
                    params={"content": "true"},
                    timeout=15,
                )
                _handle_http_status(response, provider)
                payload = _parse_json(response)
                items = payload.get("jobs", [])
                if not isinstance(items, list):
                    raise JobProviderError(
                        "Greenhouse returned an invalid jobs list.",
                        code="invalid_response",
                        status_code=502,
                    )
                for item in items:
                    normalized = _normalize(
                        provider,
                        item,
                        "",  # Let opportunities.normalise infer role_id per job title
                        board=board,
                        company_override=cfg["greenhouse_company"],
                    )
                    if not normalized:
                        continue
                    if location and not opportunities.location_matches(normalized["location"], location):
                        continue
                    jobs.append(normalized)
            return jobs[:limit]

        if provider == "adzuna":
            params = {
                "app_id": cfg["app_id"],
                "app_key": cfg["key"],
                "results_per_page": min(limit, 50),
                "what": role,
                "content-type": "application/json",
            }
            if location:
                params["where"] = location
            response = httpx.get(
                f"https://api.adzuna.com/v1/api/jobs/{cfg['country']}/search/1",
                params=params,
                timeout=15,
            )
            _handle_http_status(response, provider)
            items = _parse_json(response).get("results", [])
        elif provider == "jsearch":
            response = httpx.get(
                "https://jsearch.p.rapidapi.com/search",
                params={
                    "query": f"{role} fresher {location}".strip(),
                    "num_pages": 1,
                    "country": cfg["country"],
                },
                headers={
                    "X-RapidAPI-Key": cfg["key"],
                    "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
                },
                timeout=15,
            )
            _handle_http_status(response, provider)
            items = _parse_json(response).get("data", [])
        else:  # jooble
            response = httpx.post(
                f"https://jooble.org/api/{cfg['key']}",
                json={"keywords": role, "location": location},
                timeout=15,
            )
            _handle_http_status(response, provider)
            items = _parse_json(response).get("jobs", [])
    except JobProviderError:
        raise
    except httpx.TimeoutException as exc:
        raise JobProviderError(
            "Live job provider timed out. Cached and curated listings remain available.",
            code="timeout",
            status_code=504,
        ) from exc
    except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
        raise JobProviderError(
            "Live job provider unavailable. Cached and curated listings remain available.",
            code="provider_unavailable",
            status_code=503,
        ) from exc

    if not isinstance(items, list):
        raise JobProviderError(
            "Live job provider returned an invalid items list.",
            code="invalid_response",
            status_code=502,
        )
    for item in items:
        try:
            normalized = _normalize(provider, item, role_id)
        except (ValueError, TypeError, AttributeError, OverflowError) as exc:
            raise JobProviderError("Invalid job listing from provider.",
                                   code="invalid_response", status_code=502) from exc
        if normalized:
            jobs.append(normalized)
    return jobs[:limit]

"""Optional live job import from licensed aggregators or public employer job boards.

LinkedIn, Naukri, and Indeed do not expose open public job APIs and their terms
forbid scraping, so this module only talks to providers with documented public
or licensed APIs:
- Greenhouse Job Board API (unauthenticated public GET for approved boards)
- Lever Postings API (unauthenticated public GET for approved boards)
- Ashby Job Posting API (unauthenticated public GET for approved boards)
- Adzuna (requires JOBS_APP_ID and JOBS_API_KEY)
- JSearch via RapidAPI (requires JOBS_API_KEY)
- Jooble (requires JOBS_API_KEY)

Without configuration, the curated dataset and manual imports are used.
"""
from __future__ import annotations

import html
import os
import re
import time
from datetime import datetime, timezone
from urllib.parse import quote, urlparse

import httpx

from . import opportunities
from .catalog import skills_in

ALLOWED_PROVIDER_HOSTS = frozenset({
    "boards-api.greenhouse.io",
    "api.lever.co",
    "api.ashbyhq.com",
    "api.adzuna.com",
    "jsearch.p.rapidapi.com",
    "jooble.org",
})

_PROVIDER_COOLDOWN: dict[str, float] = {}


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in (value or "").split(",") if item.strip()]


def _safe_provider_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https" or (parsed.hostname or "").lower() not in ALLOWED_PROVIDER_HOSTS:
        raise JobProviderError(
            "Blocked unapproved job provider host.",
            code="unapproved_host",
            status_code=400,
        )
    return url


def config() -> dict:
    raw_providers = (os.getenv("JOBS_PROVIDERS") or os.getenv("JOBS_PROVIDER") or "").strip().lower()
    providers = _split_csv(raw_providers)
    key = os.getenv("JOBS_API_KEY") or os.getenv("JOBS_APP_KEY") or ""
    app_id = os.getenv("JOBS_APP_ID") or ""
    country = (os.getenv("JOBS_COUNTRY") or "in").strip().lower() or "in"
    try:
        ttl_hours = max(1, int(os.getenv("JOBS_TTL_HOURS") or "6"))
    except ValueError:
        ttl_hours = 6
    greenhouse_board = (
        os.getenv("JOBS_GREENHOUSE_BOARDS")
        or os.getenv("JOBS_GREENHOUSE_BOARD")
        or os.getenv("JOBS_BOARD_TOKEN")
        or ""
    ).strip()
    greenhouse_company = (os.getenv("JOBS_GREENHOUSE_COMPANY") or "").strip()
    lever_board = (os.getenv("JOBS_LEVER_BOARDS") or os.getenv("JOBS_LEVER_BOARD") or "").strip()
    lever_company = (os.getenv("JOBS_LEVER_COMPANY") or "").strip()
    ashby_board = (os.getenv("JOBS_ASHBY_BOARDS") or os.getenv("JOBS_ASHBY_BOARD") or "").strip()
    ashby_company = (os.getenv("JOBS_ASHBY_COMPANY") or "").strip()

    if not providers or providers == ["multi"]:
        inferred: list[str] = []
        if greenhouse_board:
            inferred.append("greenhouse")
        if lever_board:
            inferred.append("lever")
        if ashby_board:
            inferred.append("ashby")
        if providers == ["multi"]:
            if key and app_id:
                inferred.append("adzuna")
            providers = inferred

    active_providers: list[str] = []
    for p in providers:
        if p == "greenhouse" and greenhouse_board:
            active_providers.append(p)
        elif p == "lever" and lever_board:
            active_providers.append(p)
        elif p == "ashby" and ashby_board:
            active_providers.append(p)
        elif p == "adzuna" and key and app_id:
            active_providers.append(p)
        elif p in ("jsearch", "jooble") and key:
            active_providers.append(p)

    primary = providers[0] if len(providers) == 1 else (",".join(active_providers) if active_providers else "")
    return {
        "provider": primary,
        "providers": active_providers,
        "key": key,
        "app_id": app_id,
        "country": country,
        "ttl_hours": ttl_hours,
        "greenhouse_board": greenhouse_board,
        "greenhouse_company": greenhouse_company,
        "lever_board": lever_board,
        "lever_company": lever_company,
        "ashby_board": ashby_board,
        "ashby_company": ashby_company,
        "enabled": bool(active_providers),
    }


def status() -> dict:
    cfg = config()
    boards: list[str] = []
    for b in _split_csv(cfg["greenhouse_board"]):
        boards.append(f"greenhouse:{b}")
    for b in _split_csv(cfg["lever_board"]):
        boards.append(f"lever:{b}")
    for b in _split_csv(cfg["ashby_board"]):
        boards.append(f"ashby:{b}")
    return {
        "enabled": cfg["enabled"],
        "provider": cfg["provider"] or None,
        "providers": cfg["providers"],
        "ttl_hours": cfg["ttl_hours"],
        "board": cfg["greenhouse_board"] or None,
        "boards": boards,
    }


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:40]


def _clean_html(value: str) -> str:
    text = html.unescape(str(value or ""))
    text = re.sub(r"<(?:br\b[^>]*|/(?:p|li|div|h[1-6]))>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", " ", text)
    return "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())


def _salary(low, high, currency: str = "") -> str:
    if not low and not high:
        return "Not disclosed"
    prefix = f"{currency.strip()} " if currency and str(currency).strip() else ""
    if low and high:
        return f"{prefix}{int(low)}–{int(high)}"
    return f"{prefix}{int(low or high)}"


def _infer_work_mode(title: str, location: str, description: str, explicit_remote: bool = False, workplace_type: str = "") -> str:
    wt = (workplace_type or "").strip().casefold()
    if explicit_remote or wt == "remote":
        return "Remote"
    if wt == "hybrid":
        return "Hybrid"
    if wt in ("onsite", "on-site", "on_site"):
        return "On-site"
    combined = f"{title} {location} {description[:400]}".casefold()
    if any(token in combined for token in ("remote", "work from home", "wfh", "anywhere in india")):
        return "Remote"
    if "hybrid" in combined:
        return "Hybrid"
    if any(token in combined for token in ("on-site", "onsite", "in-office", "in office")):
        return "On-site"
    return "Not specified"


def _extract_experience(title: str, description: str) -> str:
    text = f"{title}\n{description[:1500]}"
    m = re.search(r"\b(0\s*[-–to]+\s*[12]|[1-5]\s*[-–to]+\s*[2-9])\s*(?:\+)?\s*years?\b", text, re.I)
    if m:
        return re.sub(r"\s+", " ", m.group(0)).strip()
    m2 = re.search(r"\b([1-9]\d?\+)\s*years?\s*(?:of\s+)?(?:relevant\s+|professional\s+)?experience\b", text, re.I)
    if m2:
        return f"{m2.group(1)} years"
    if re.search(r"\bno\s+(?:prior\s+)?(?:work\s+|professional\s+)?experience\s+(?:is\s+)?required\b", text, re.I):
        return "No experience"
    return "Not specified"


def _ms_to_iso_date(ms_val) -> str:
    try:
        ts = float(ms_val) / 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()
    except (TypeError, ValueError, OSError):
        return ""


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
    workplace_type = ""
    verified = False
    employment_type = ""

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
    elif provider == "lever":
        title = str(item.get("text") or item.get("title") or "").strip()
        company = (
            company_override
            or str(item.get("company") or "").strip()
            or board.replace("-", " ").replace("_", " ").strip().title()
            or "Employer"
        )
        cats = item.get("categories") if isinstance(item.get("categories"), dict) else {}
        location = str(cats.get("location") or item.get("location") or "Not specified").strip()
        commitment = str(cats.get("commitment") or "").strip()
        if commitment:
            employment_type = commitment
        workplace_type = str(item.get("workplaceType") or "")
        desc_plain = item.get("descriptionPlain") or ""
        if not desc_plain:
            desc_plain = _clean_html(item.get("description") or "")
        lists_text = ""
        if isinstance(item.get("lists"), list):
            parts = []
            for block in item["lists"]:
                if isinstance(block, dict):
                    parts.append(str(block.get("text") or ""))
                    parts.append(_clean_html(block.get("content") or ""))
            lists_text = "\n".join(p for p in parts if p)
        description = "\n".join(p for p in (desc_plain, lists_text) if p).strip()
        url = str(item.get("hostedUrl") or item.get("applyUrl") or "").strip()
        posted = _ms_to_iso_date(item.get("createdAt"))
        sr = item.get("salaryRange") if isinstance(item.get("salaryRange"), dict) else {}
        salary = _salary(sr.get("min"), sr.get("max"), sr.get("currency") or "")
        job_id = str(item.get("id") or "")
        source = f"Lever ({company})"
        verified = True
    elif provider == "ashby":
        if item.get("isListed") is False:
            return None
        title = str(item.get("title") or "").strip()
        company = (
            company_override
            or str(item.get("companyName") or "").strip()
            or board.replace("-", " ").replace("_", " ").strip().title()
            or "Employer"
        )
        locs = [str(item.get("location") or "").strip()]
        for sec in item.get("secondaryLocations") or []:
            if isinstance(sec, dict) and sec.get("location"):
                locs.append(str(sec["location"]).strip())
        location = ", ".join(dict.fromkeys(l for l in locs if l)) or "Not specified"
        explicit_remote = bool(item.get("isRemote"))
        workplace_type = str(item.get("workplaceType") or "")
        employment_type = str(item.get("employmentType") or "")
        description = str(item.get("descriptionPlain") or "").strip() or _clean_html(item.get("descriptionHtml") or "")
        url = str(item.get("applyUrl") or item.get("jobUrl") or "").strip()
        posted = str(item.get("publishedAt") or "")[:10]
        comp = item.get("compensation") if isinstance(item.get("compensation"), dict) else {}
        salary = str(
            comp.get("scrapeableCompensationSalarySummary")
            or comp.get("compensationTierSummary")
            or "Not disclosed"
        ).strip()
        job_id = str(item.get("id") or _slug(f"{company}-{title}-{url}"))
        source = f"Ashby ({company})"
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
    mode = _infer_work_mode(
        title,
        location,
        description,
        explicit_remote=explicit_remote,
        workplace_type=workplace_type,
    )
    haystack = f"{title} {description}"
    skills = skills_in(haystack)[:12]
    prefix = f"{provider}-{board}" if provider in ("greenhouse", "lever", "ashby") and board else provider
    external_id = job_id or _slug(f"{company}-{title}-{location}")

    record = {
        "id": f"live-{prefix}-{external_id}"[:120],
        "external_id": external_id[:120],
        "provider": provider,
        "company": company[:160],
        "title": title[:160],
        "role": title[:160],
        "role_id": role_id,
        "location": location[:160],
        "mode": mode,
        "experience": _extract_experience(title, description),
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
    if employment_type:
        record["employment_type"] = employment_type[:60]
    return record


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


def _parse_json(response: httpx.Response):
    try:
        payload = response.json()
    except ValueError as exc:
        raise JobProviderError(
            "Live job provider returned malformed JSON.",
            code="invalid_response",
            status_code=502,
        ) from exc
    if not isinstance(payload, (dict, list)):
        raise JobProviderError(
            "Live job provider returned an unexpected payload shape.",
            code="invalid_response",
            status_code=502,
        )
    return payload


def _check_cooldown(provider: str) -> None:
    until = _PROVIDER_COOLDOWN.get(provider, 0.0)
    if until > time.monotonic():
        remaining = max(1, int(until - time.monotonic()))
        raise JobProviderError(
            f"{provider.title()} rate limit cooldown active ({remaining}s remaining).",
            code="quota_exhausted",
            status_code=429,
            retry_after=remaining,
        )


def _fetch_single_provider(
    provider: str,
    cfg: dict,
    role: str,
    role_id: str,
    location: str,
    limit: int,
) -> list[dict]:
    _check_cooldown(provider)
    jobs: list[dict] = []

    try:
        if provider == "greenhouse":
            boards = _split_csv(cfg["greenhouse_board"])
            errors: list[str] = []
            for board in boards:
                try:
                    url = _safe_provider_url(f"https://boards-api.greenhouse.io/v1/boards/{quote(board, safe='')}/jobs")
                    response = httpx.get(url, params={"content": "true"}, timeout=15)
                    _handle_http_status(response, provider)
                    payload = _parse_json(response)
                    if not isinstance(payload, dict) or not isinstance(payload.get("jobs", []), list):
                        raise JobProviderError("Greenhouse returned an invalid jobs list.", code="invalid_response", status_code=502)
                    for item in payload.get("jobs", []):
                        normalized = _normalize(provider, item, "", board=board, company_override=cfg["greenhouse_company"])
                        if not normalized:
                            continue
                        if location and not opportunities.location_matches(normalized["location"], location):
                            continue
                        jobs.append(normalized)
                except JobProviderError as exc:
                    if len(boards) == 1:
                        raise
                    errors.append(f"{board}: {exc}")
                except httpx.TimeoutException as exc:
                    if len(boards) == 1:
                        raise JobProviderError("Live job provider timed out. Cached and curated listings remain available.", code="timeout", status_code=504) from exc
                    errors.append(f"{board}: timed out")
                except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
                    if len(boards) == 1:
                        raise JobProviderError("Live job provider unavailable. Cached and curated listings remain available.", code="provider_unavailable", status_code=503) from exc
                    errors.append(f"{board}: unavailable")
            if not jobs and errors:
                raise JobProviderError(f"Greenhouse boards failed ({'; '.join(errors)}).", code="provider_unavailable", status_code=503)
            return jobs[:limit]

        if provider == "lever":
            boards = _split_csv(cfg["lever_board"])
            errors = []
            for board in boards:
                try:
                    url = _safe_provider_url(f"https://api.lever.co/v0/postings/{quote(board, safe='')}")
                    response = httpx.get(url, params={"mode": "json"}, timeout=15)
                    _handle_http_status(response, provider)
                    items = _parse_json(response)
                    if not isinstance(items, list):
                        raise JobProviderError("Lever returned an invalid postings list.", code="invalid_response", status_code=502)
                    for item in items:
                        normalized = _normalize(provider, item, "", board=board, company_override=cfg["lever_company"])
                        if not normalized:
                            continue
                        if location and not opportunities.location_matches(normalized["location"], location):
                            continue
                        jobs.append(normalized)
                except JobProviderError as exc:
                    if len(boards) == 1:
                        raise
                    errors.append(f"{board}: {exc}")
                except httpx.TimeoutException as exc:
                    if len(boards) == 1:
                        raise JobProviderError("Lever timed out. Cached and curated listings remain available.", code="timeout", status_code=504) from exc
                    errors.append(f"{board}: timed out")
                except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
                    if len(boards) == 1:
                        raise JobProviderError("Lever unavailable. Cached and curated listings remain available.", code="provider_unavailable", status_code=503) from exc
                    errors.append(f"{board}: unavailable")
            if not jobs and errors:
                raise JobProviderError(f"Lever boards failed ({'; '.join(errors)}).", code="provider_unavailable", status_code=503)
            return jobs[:limit]

        if provider == "ashby":
            boards = _split_csv(cfg["ashby_board"])
            errors = []
            for board in boards:
                try:
                    url = _safe_provider_url(f"https://api.ashbyhq.com/posting-api/job-board/{quote(board, safe='')}")
                    response = httpx.get(url, params={"includeCompensation": "true"}, timeout=15)
                    _handle_http_status(response, provider)
                    payload = _parse_json(response)
                    if not isinstance(payload, dict) or not isinstance(payload.get("jobs", []), list):
                        raise JobProviderError("Ashby returned an invalid jobs list.", code="invalid_response", status_code=502)
                    for item in payload.get("jobs", []):
                        normalized = _normalize(provider, item, "", board=board, company_override=cfg["ashby_company"])
                        if not normalized:
                            continue
                        if location and not opportunities.location_matches(normalized["location"], location):
                            continue
                        jobs.append(normalized)
                except JobProviderError as exc:
                    if len(boards) == 1:
                        raise
                    errors.append(f"{board}: {exc}")
                except httpx.TimeoutException as exc:
                    if len(boards) == 1:
                        raise JobProviderError("Ashby timed out. Cached and curated listings remain available.", code="timeout", status_code=504) from exc
                    errors.append(f"{board}: timed out")
                except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
                    if len(boards) == 1:
                        raise JobProviderError("Ashby unavailable. Cached and curated listings remain available.", code="provider_unavailable", status_code=503) from exc
                    errors.append(f"{board}: unavailable")
            if not jobs and errors:
                raise JobProviderError(f"Ashby boards failed ({'; '.join(errors)}).", code="provider_unavailable", status_code=503)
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
            url = _safe_provider_url(f"https://api.adzuna.com/v1/api/jobs/{quote(cfg['country'], safe='')}/search/1")
            response = httpx.get(url, params=params, timeout=15)
            _handle_http_status(response, provider)
            payload = _parse_json(response)
            items = payload.get("results", []) if isinstance(payload, dict) else None
        elif provider == "jsearch":
            url = _safe_provider_url("https://jsearch.p.rapidapi.com/search")
            response = httpx.get(
                url,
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
            payload = _parse_json(response)
            items = payload.get("data", []) if isinstance(payload, dict) else None
        else:  # jooble
            url = _safe_provider_url(f"https://jooble.org/api/{cfg['key']}")
            response = httpx.post(
                url,
                json={"keywords": role, "location": location},
                timeout=15,
            )
            _handle_http_status(response, provider)
            payload = _parse_json(response)
            items = payload.get("jobs", []) if isinstance(payload, dict) else None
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


def fetch_with_status(role: str, role_id: str, location: str = "", limit: int = 40) -> dict:
    cfg = config()
    if not cfg["enabled"]:
        return {"jobs": [], "errors": [], "providers": []}
    providers = cfg["providers"]
    all_jobs: list[dict] = []
    errors: list[dict] = []
    succeeded: list[str] = []
    per_provider_limit = max(10, limit)
    for provider in providers:
        try:
            fetched = _fetch_single_provider(provider, cfg, role, role_id, location, per_provider_limit)
            all_jobs.extend(fetched)
            succeeded.append(provider)
        except JobProviderError as exc:
            errors.append({
                "provider": provider,
                "code": exc.code,
                "status_code": exc.status_code,
                "retry_after": exc.retry_after,
                "message": str(exc),
            })
    if not all_jobs and errors and len(errors) == len(providers):
        first = errors[0]
        raise JobProviderError(
            first["message"],
            code=first["code"],
            status_code=first["status_code"],
            retry_after=first.get("retry_after"),
        )
    return {
        "jobs": all_jobs[:limit],
        "errors": errors,
        "providers": succeeded,
    }


def fetch(role: str, role_id: str, location: str = "", limit: int = 20) -> list[dict]:
    return fetch_with_status(role, role_id, location=location, limit=limit)["jobs"]

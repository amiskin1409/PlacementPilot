"""Optional live job import from a licensed aggregator.

LinkedIn and Naukri do not expose a public jobs API and their terms forbid
scraping, so this module only talks to providers that allow it: Adzuna,
JSearch (RapidAPI) or Jooble. Without a key, the curated dataset is used.
"""
from __future__ import annotations

import os
import re

import httpx

from .catalog import skills_in


def config() -> dict:
    provider = (os.getenv("JOBS_PROVIDER") or "").strip().lower()
    key = os.getenv("JOBS_API_KEY") or os.getenv("JOBS_APP_KEY") or ""
    app_id = os.getenv("JOBS_APP_ID") or ""
    country = os.getenv("JOBS_COUNTRY") or "in"
    ttl_hours = int(os.getenv("JOBS_TTL_HOURS") or "6")
    enabled = (
        (provider == "adzuna" and bool(key and app_id))
        or (provider in ("jsearch", "jooble") and bool(key))
    )
    return {
        "provider": provider,
        "key": key,
        "app_id": app_id,
        "country": country,
        "ttl_hours": ttl_hours,
        "enabled": enabled,
    }


def status() -> dict:
    cfg = config()
    return {"enabled": cfg["enabled"], "provider": cfg["provider"] or None, "ttl_hours": cfg["ttl_hours"]}


def _slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:40]


def _salary(low, high) -> str:
    if not low and not high:
        return "Not disclosed"
    if low and high:
        return f"{int(low)}–{int(high)}"
    return str(int(low or high))


def _normalize(provider: str, item: dict, role_id: str) -> dict | None:
    if provider == "adzuna":
        title = item.get("title") or ""
        company = (item.get("company") or {}).get("display_name") or "Company"
        location = (item.get("location") or {}).get("display_name") or "India"
        description = item.get("description") or ""
        url = item.get("redirect_url") or ""
        posted = (item.get("created") or "")[:10]
        salary = _salary(item.get("salary_min"), item.get("salary_max"))
        job_id = item.get("id")
    elif provider == "jsearch":
        title = item.get("job_title") or ""
        company = item.get("employer_name") or "Company"
        location = ", ".join(filter(None, [item.get("job_city"), item.get("job_country")])) or "India"
        description = item.get("job_description") or ""
        url = item.get("job_apply_link") or ""
        posted = (item.get("job_posted_at_datetime_utc") or "")[:10]
        salary = "Not disclosed"
        job_id = item.get("job_id")
    else:  # jooble
        title = item.get("title") or ""
        company = item.get("company") or "Company"
        location = item.get("location") or "India"
        description = re.sub(r"<[^>]+>", " ", item.get("snippet") or "")
        url = item.get("link") or ""
        posted = (item.get("updated") or "")[:10]
        salary = item.get("salary") or "Not disclosed"
        job_id = item.get("id") or _slug(f"{company}-{title}-{location}")

    if not title or not url:
        return None
    haystack = f"{title} {description}"
    skills = skills_in(haystack)[:10]
    return {
        "id": f"live-{provider}-{job_id}",
        "company": company,
        "role": title[:120],
        "role_id": role_id,
        "location": location[:120],
        "mode": "On-site",
        "experience": "Not specified",
        "salary": salary,
        "posted": posted or "",
        "skills": skills,
        "description": re.sub(r"\s+", " ", description)[:500],
        "apply_url": url,
        "source": f"{provider.title()} (live)",
        "live": True,
    }


class JobProviderError(Exception):
    """External job listings could not be retrieved."""


def fetch(role: str, role_id: str, location: str = "", limit: int = 20) -> list[dict]:
    cfg = config()
    if not cfg["enabled"]:
        return []
    provider = cfg["provider"]
    try:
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
            response.raise_for_status()
            items = response.json().get("results", [])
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
            response.raise_for_status()
            items = response.json().get("data", [])
        else:  # jooble
            response = httpx.post(
                f"https://jooble.org/api/{cfg['key']}",
                json={"keywords": role, "location": location},
                timeout=15,
            )
            response.raise_for_status()
            items = response.json().get("jobs", [])
    except (httpx.HTTPError, ValueError, TypeError, AttributeError) as exc:
        raise JobProviderError("Live job provider unavailable.") from exc
    jobs = []
    for item in items:
        normalized = _normalize(provider, item, role_id)
        if normalized:
            jobs.append(normalized)
    return jobs[:limit]

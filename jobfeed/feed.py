"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json, re
from pathlib import Path

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}

_ROOT = Path(__file__).resolve().parent.parent
_NUM = re.compile(r"\d+(?:\.\d+)?")
_FRESHER = re.compile(r"\bfreshers?\b|\bintern(?:ship)?s?\b")
_MONTHS = re.compile(r"\b(?:months?|mos?)\b")


def load(path="data/jobs.json"):
    p = Path(path)
    if not p.is_absolute() and not p.exists():
        p = _ROOT / p  # works no matter which folder the app is started from
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _squash(s):
    return " ".join(str(s or "").split())


def normalize_city(city):
    if not isinstance(city, str):
        return city
    c = _squash(city)
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    if not isinstance(experience, str):
        return None
    e = experience.lower()
    if _FRESHER.search(e):
        return 0
    nums = _NUM.findall(e)
    if not nums:
        return None
    if _MONTHS.search(e) and not re.search(r"\b(?:years?|yrs?)\b", e):
        return 0  # "6 months" is under a year
    first = float(nums[0])  # lowest bound comes first: "0-2 yrs" -> 0, "1-3 years" -> 1
    return int(first) if first.is_integer() else first


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1


def _key(job):
    f = lambda v: _squash(v).casefold()
    return (f(job.get("company")), f(job.get("title")), f(normalize_city(job.get("city") or "")))


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city, ignoring case and spacing).
    The first copy is kept; tracking params in the URL never matter because the URL is not part of the key."""
    seen, out = set(), []
    for j in jobs:
        k = _key(j)
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def _clean(jobs, fresher_only):
    # Filter freshers BEFORE deduping, so a senior post that shares company+title+city
    # can never hide a fresher post.
    pool = [j for j in jobs if is_fresher(j)] if fresher_only else list(jobs)
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe(pool)]


def fresher_feed(jobs):
    return _clean(jobs, True)


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Clean the jobs, optionally filter by city / title text, and return them newest first.
    city accepts aliases and any casing ('bangalore' finds Bengaluru). role_contains is a
    case-insensitive substring of the title. Inputs are never modified."""
    rows = _clean(jobs, fresher_only)
    if city and _squash(city):
        want = _squash(normalize_city(city)).casefold()
        rows = [j for j in rows if _squash(j.get("city")).casefold() == want]
    if role_contains and _squash(role_contains):
        needle = _squash(role_contains).casefold()
        rows = [j for j in rows if needle in _squash(j.get("title")).casefold()]
    rows.sort(key=lambda j: str(j.get("posted_on") or ""), reverse=True)  # ISO dates sort as text; ties keep data order
    return rows

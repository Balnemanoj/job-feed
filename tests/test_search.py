import copy
import pytest
from jobfeed.feed import load, search, fresher_feed, dedupe, is_fresher, min_years, normalize_city

def J(i, title="Data Analyst", city="Pune", exp="Fresher", day="2026-11-10", company="Acme"):
    return {"id": i, "title": title, "company": company, "city": city, "experience": exp, "posted_on": day, "url": f"https://x/{i}"}

def test_search_filters_city_with_aliases_and_case():
    jobs = [J("1", city="bangalore"), J("2", city="Pune", company="B"), J("3", city="Bengaluru", company="C")]
    assert {j["id"] for j in search(jobs, city="BANGALORE")} == {"1", "3"}
    assert {j["id"] for j in search(jobs, city=" pune ")} == {"2"}

def test_search_role_contains_is_case_insensitive_and_newest_first():
    jobs = [J("1", day="2026-11-01"), J("2", title="Senior Analyst", day="2026-11-20", exp="0-2 yrs", company="B"), J("3", title="Designer", company="C")]
    out = search(jobs, role_contains="ANALYST")
    assert [j["id"] for j in out] == ["2", "1"]

def test_search_fresher_only_flag():
    jobs = [J("1", exp="1-3 years"), J("2", exp="2+ years", company="B")]
    assert [j["id"] for j in search(jobs)] == ["1"]
    assert {j["id"] for j in search(jobs, fresher_only=False)} == {"1", "2"}

def test_search_does_not_mutate_input_and_normalizes_city():
    jobs = [J("1", city="gurgaon")]
    before = copy.deepcopy(jobs)
    assert search(jobs)[0]["city"] == "Gurugram"
    assert jobs == before

def test_senior_twin_cannot_hide_a_fresher_post():
    jobs = [J("1", exp="5+ years"), J("2", exp="Fresher", day="2026-11-12")]
    assert [j["id"] for j in fresher_feed(jobs)] == ["2"]

def test_dedupe_merges_city_aliases_and_keeps_first():
    a, b = J("1", city="Bangalore"), J("2", city="bengaluru")
    assert dedupe([a, b]) == [a]

def test_experience_parsing_edge_cases():
    assert min_years("0 to 1 year") == 0 and min_years("2+ years") == 2
    assert min_years("6 months") == 0 and min_years("1.5-3 years") == 1.5
    assert min_years("Freshers welcome") == 0 and min_years("") is None and min_years(None) is None
    assert is_fresher(J("1", exp="1-3 years")) and not is_fresher(J("1", exp="2+ years"))

def test_real_data_feed_is_clean_and_sorted():
    jobs = load()
    out = search(jobs)
    assert out and all(is_fresher(j) for j in out)
    assert [j["posted_on"] for j in out] == sorted((j["posted_on"] for j in out), reverse=True)
    assert len({(j["company"].lower(), j["title"].lower(), j["city"].lower()) for j in out}) == len(out)
    assert not {"bangalore", "Bangalore", "PUNE", "Delhi", "Gurgaon", "Navi Mumbai"} & {j["city"] for j in out}

def test_api():
    pytest.importorskip("flask")
    from app import app
    c = app.test_client()
    r = c.get("/jobs?city=Pune&q=analyst")
    assert r.status_code == 200
    data = r.get_json()
    assert isinstance(data, list) and data
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in data)
    assert [j["posted_on"] for j in data] == sorted((j["posted_on"] for j in data), reverse=True)
    assert len(c.get("/jobs?fresher_only=false").get_json()) > len(c.get("/jobs").get_json())
    assert c.get("/jobs?fresher_only=maybe").status_code == 400

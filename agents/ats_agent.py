"""
ATS Agent — Airtable Integration
---------------------------------
Pushes screened candidates into an Airtable base as an ATS.
"""

import os
import sys
import requests
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config import AIRTABLE_API_KEY, AIRTABLE_BASE_ID, AIRTABLE_TABLE

AIRTABLE_API_URL = "https://api.airtable.com/v0"


def _headers(api_key: str) -> dict:
    return {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }


def push_candidate(
    candidate: dict,
    api_key: str = None,
    base_id: str = None,
    table_name: str = None,
) -> dict:
    api_key    = api_key    or AIRTABLE_API_KEY
    base_id    = base_id    or AIRTABLE_BASE_ID
    table_name = table_name or AIRTABLE_TABLE

    # Build fields — omit empty strings for URL/Date fields as Airtable rejects them
    fields = {
        "Name":         candidate.get("name", candidate.get("filename", "Unknown")),
        "Resume File":  candidate.get("filename", ""),
        "Score":        round(float(candidate.get("score", 0)), 2),
        "Verdict":      candidate.get("verdict", ""),
        "Stage":        "New",
        "Skills":       ", ".join(candidate.get("skills", [])),
        "Explanation":  "\n".join(candidate.get("explanation", [])),
        "Job Title":    candidate.get("job_title", ""),
        "Applied At":   datetime.utcnow().strftime("%Y-%m-%d"),
    }

    # Only include optional fields if they have a value
    if candidate.get("video_link"):
        fields["Video Link"] = candidate["video_link"]

    if candidate.get("chat_summary"):
        fields["Chat Summary"] = candidate["chat_summary"]

    url = f"{AIRTABLE_API_URL}/{base_id}/{table_name}"

    try:
        resp = requests.post(
            url,
            headers=_headers(api_key),
            json={"fields": fields},
            timeout=10,
        )

        # Print real error to terminal for debugging
        if not resp.ok:
            print(f"[ATS ERROR] {resp.status_code}: {resp.text}")

        resp.raise_for_status()
        return {"success": True, "record": resp.json()}

    except requests.exceptions.HTTPError as e:
        return {"success": False, "error": str(e), "detail": resp.text}
    except Exception as e:
        return {"success": False, "error": str(e)}


def push_batch(
    candidates: list,
    api_key: str = None,
    base_id: str = None,
    table_name: str = None,
) -> list:
    """Push multiple candidates. Returns list of result dicts."""
    results = []
    for c in candidates:
        result = push_candidate(c, api_key, base_id, table_name)
        result["filename"] = c.get("filename", "")
        results.append(result)
    return results


def fetch_candidates(
    api_key: str = None,
    base_id: str = None,
    table_name: str = None,
) -> list:
    """Fetch all candidate records from Airtable."""
    api_key    = api_key    or AIRTABLE_API_KEY
    base_id    = base_id    or AIRTABLE_BASE_ID
    table_name = table_name or AIRTABLE_TABLE
    url = f"{AIRTABLE_API_URL}/{base_id}/{table_name}"
    try:
        resp = requests.get(url, headers=_headers(api_key), timeout=10)

        if not resp.ok:
            print(f"[ATS FETCH ERROR] {resp.status_code}: {resp.text}")

        resp.raise_for_status()
        records = resp.json().get("records", [])
        return [{"id": r["id"], **r["fields"]} for r in records]
    except Exception as e:
        print(f"[ATS FETCH EXCEPTION] {e}")
        return []
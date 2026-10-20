"""Read public Kaggle reference metadata when the page renderer is unavailable.

Uses read-only service methods identified in Kaggle's public application bundle.
No authentication, rules acceptance, team changes or submission actions.
Service interfaces may change; preserve local evidence and fail visibly.
"""
from __future__ import annotations

import json
import urllib.request
from pathlib import Path

BASE = "https://www.kaggle.com/api/i/"


def read_service(method: str, payload: dict, output: Path) -> dict:
    request = urllib.request.Request(
        BASE + method,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
    )
    with urllib.request.urlopen(request, timeout=45) as response:
        result = json.load(response)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    out = Path(__file__).resolve().parents[1] / "tmp" / "official"
    out.mkdir(parents=True, exist_ok=True)
    for slug in ("gemma-4-developer-agent", "gemma-4-developer-agent-paper"):
        meta = read_service("competitions.CompetitionService/GetCompetition",
                            {"competitionName": slug}, out / f"{slug}-metadata.json")
        print(slug, "metadata keys:", list(meta), flush=True)
        pages = read_service("competitions.PageService/ListPages",
                             {"competitionId": meta["id"]}, out / f"{slug}-pages.json")
        print(slug, json.dumps(pages)[:10000], flush=True)


if __name__ == "__main__":
    main()

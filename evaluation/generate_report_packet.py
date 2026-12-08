"""Generate the preselected report/excerpt packet for explicit source review."""

import argparse
import json
from pathlib import Path
import sqlite3
import requests

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "evaluation/runs/pilot-1"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    cases = json.loads((ROOT / "evaluation/report_cases.json").read_text())
    output = RUN / "report_packet.json"
    saved = (
        json.loads(output.read_text())
        if output.exists()
        else {"selection_rule": cases["selection_rule"], "cases": []}
    )
    done = {x["id"] for x in saved["cases"]}
    db = sqlite3.connect(ROOT / "veri_toplama/veriler/corpus.sqlite3")
    for case in cases["cases"]:
        if case["id"] in done:
            continue
        response = requests.post(
            args.base_url + "/api/generate-report",
            json={
                "topic": case["topic"],
                "n_papers": case["n_papers"],
                "language": "en",
            },
            timeout=240,
        )
        response.raise_for_status()
        report = response.json()
        evidence = []
        for citation in report["citations"]:
            row = db.execute(
                "select payload from papers where id=?", (citation["paper_id"],)
            ).fetchone()
            if row is None:
                raise ValueError("Unknown paper identity")
            paper = json.loads(row[0])
            excerpt = (paper["title"] + "\n\n" + paper["abstract"])[:1600]
            evidence.append({**citation, "excerpt_seen_by_generator": excerpt})
        saved["cases"].append({**case, "report": report, "evidence": evidence})
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(saved, ensure_ascii=False, indent=2))
        print(
            json.dumps(
                {"report_case": case["id"], "source_ids": report.get("citation_check")}
            ),
            flush=True,
        )
    db.close()


if __name__ == "__main__":
    main()

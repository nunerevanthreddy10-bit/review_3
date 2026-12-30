"""Compares a rank with last year's official closing ranks.

This never uses the prediction model. It only reads the CSV files built from the
official counselling PDFs by training/build_cutoffs.py.
"""

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "data" / "cutoffs"

# How a rank compares with a closing rank. A closing rank of 10,000 means the last
# seat went to rank 10,000, so a smaller rank is better.
BANDS = [("comfortable", 0.80), ("within", 1.00), ("close", 1.10)]


def band(rank: int, closing: int) -> str:
    for name, limit in BANDS:
        if rank <= closing * limit:
            return name
    return "beyond"


class Cutoffs:
    def __init__(self, root: Path = ROOT):
        self.exams = json.loads((root / "exams.json").read_text(encoding="utf-8"))
        self.rows = {key: [] for key in self.exams}
        for path in sorted(root.glob("*.csv")):
            with open(path, newline="", encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    row["closing_rank"] = int(row["closing_rank"])
                    row["year"] = int(row["year"])
                    self.rows[row["exam"]].append(row)

    def options(self) -> list:
        result = []
        for key, info in self.exams.items():
            rows = self.rows[key]
            seen = lambda field: list(dict.fromkeys(r[field] for r in rows if r[field]))
            result.append({
                "exam": key, **info, "available": bool(rows), "records": len(rows),
                "colleges": len({r["college_code"] for r in rows}),
                "categories": seen("category"), "genders": seen("gender"), "regions": seen("region"),
                "courses": sorted(seen("course")),
            })
        return result

    def check(self, exam, rank, category, gender=None, region=None, course=None, college=None,
              show_beyond=False, page=1, size=25) -> dict:
        info, rows = self.exams[exam], self.rows[exam]
        if not rows:
            return {"available": False, "message": info["missing"], "total": 0, "counts": {}, "results": []}
        if category not in {r["category"] for r in rows}:
            raise ValueError(f"{category} is not a category in the {info['label']} data.")
        needle = (college or "").strip().lower()
        matches = []
        for r in rows:
            if r["category"] != category or (gender and r["gender"] not in (gender, "Any")):
                continue
            if (region and r["region"] != region) or (course and r["course"] != course):
                continue
            if needle and needle not in f"{r['college']} {r['college_code']} {r['place']}".lower():
                continue
            matches.append({**r, "band": band(rank, r["closing_rank"])})
        counts = {name: sum(m["band"] == name for m in matches) for name in ("comfortable", "within", "close", "beyond")}
        shown = [m for m in matches if show_beyond or m["band"] != "beyond"]
        # The most competitive seats that this rank could still reach come first.
        shown.sort(key=lambda m: (m["band"] in ("close", "beyond"), m["closing_rank"] if m["band"] not in ("beyond",)
                                  else m["closing_rank"] + 10**9, m["college"]))
        start = (page - 1) * size
        return {"available": True, "message": "", "total": len(shown), "counts": counts,
                "page": page, "pages": max(-(-len(shown) // size), 1), "results": shown[start:start + size]}

"""Turn the official counselling PDFs in data/cutoffs/source/ into one tidy CSV.

Run from ml-service/:  python training/build_cutoffs.py   (needs pdfplumber)

Every number in the output is copied from a PDF cell. Blank cells are skipped,
never filled in.
"""
import csv
import re
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parents[1] / "data" / "cutoffs"
SRC = ROOT / "source"
FIELDS = ["exam", "exam_label", "year", "round", "college_code", "college", "place",
          "course_code", "course", "region", "category", "gender", "closing_rank"]

# Only codes whose meaning is well established. Any other code is shown as printed.
BRANCHES = {
    "AGR": "Agricultural Engineering", "AID": "Artificial Intelligence and Data Science",
    "AIM": "Artificial Intelligence and Machine Learning", "AI": "Artificial Intelligence",
    "ASE": "Aerospace Engineering", "AUT": "Automobile Engineering", "BIO": "Biotechnology",
    "CHE": "Chemical Engineering", "CIV": "Civil Engineering",
    "CSE": "Computer Science and Engineering", "CSD": "CSE (Data Science)",
    "CSM": "CSE (AI and Machine Learning)", "CSC": "CSE (Cyber Security)",
    "CAI": "CSE (Artificial Intelligence)",
    "ECE": "Electronics and Communication Engineering",
    "EEE": "Electrical and Electronics Engineering",
    "EIE": "Electronics and Instrumentation Engineering", "INF": "Information Technology",
    "MEC": "Mechanical Engineering", "MIN": "Mining Engineering",
    "MET": "Metallurgical Engineering", "PET": "Petroleum Engineering",
    "FDT": "Food Technology", "PHM": "B.Pharmacy", "PHD": "Pharm.D",
}


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def eapcet():
    """AP EAPCET 2024, MPC stream: one row per college and branch, 18 rank columns."""
    groups = ["OC", "SC", "ST", "BC-A", "BC-B", "BC-C", "BC-D", "BC-E", "EWS"]
    columns = [(g, s) for g in groups for s in ("Boys", "Girls")]
    serials = []
    with pdfplumber.open(SRC / "ap_eapcet_mpc_2024_last_ranks.pdf") as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for row in table:
                    if not clean(row[0]).isdigit():
                        continue
                    assert len(row) == 31, row
                    serials.append(int(row[0]))
                    code = clean(row[11])
                    for (category, gender), cell in zip(columns, row[12:30]):
                        cell = clean(cell).replace(" ", "")
                        if not cell:
                            continue
                        assert cell.isdigit(), (row[0], cell)
                        yield {
                            "exam": "EAMCET", "exam_label": "AP EAPCET (EAMCET) MPC", "year": 2024,
                            "round": "Final", "college_code": clean(row[1]), "college": clean(row[2]),
                            "place": clean(row[6]), "course_code": code,
                            "course": BRANCHES.get(code, code), "region": clean(row[10]),
                            "category": category, "gender": gender, "closing_rank": int(cell),
                        }
    assert serials == list(range(1, len(serials) + 1)), "a row of the PDF was missed"
    print("EAPCET college-branch rows:", len(serials))


def pgcet():
    """Karnataka PGCET 2025 M.Tech, round 1. College names sit above each table."""
    with pdfplumber.open(SRC / "kea_pgcet_mtech_2025_round1.pdf") as pdf:
        current = None
        for page in pdf.pages:
            tables = page.find_tables()
            names = [(m["top"], clean(m["text"])) for m in page.search(r"College:[^\n]*")]
            for table in tables:
                above = [n for n in names if n[0] < table.bbox[1]]
                if above:
                    current = max(above)[1]
                code, name = re.match(r"College:\s*(\S+)\s+(.*)", current).groups()
                rows = table.extract()
                header = [clean(c) for c in rows[0]]
                assert header[0] == "Course Name", header
                for row in rows[1:]:
                    for category, cell in zip(header[1:], row[1:]):
                        cell = clean(cell)
                        if cell in ("", "--"):
                            continue
                        assert cell.isdigit(), row
                        yield {
                            "exam": "PGCET", "exam_label": "Karnataka PGCET M.Tech", "year": 2025,
                            "round": "Round 1", "college_code": code, "college": name, "place": "Karnataka",
                            "course_code": "", "course": clean(row[0]), "region": "Rest of Karnataka",
                            "category": category, "gender": "Any", "closing_rank": int(cell),
                        }


def neet():
    """NTRUHS MBBS 2025-26, last all-India NEET ranks up to phase 3 (state quota seats)."""
    columns = {"BC-A": 2, "BC-B": 4, "BC-C": 6, "BC-D": 8, "BC-E": 10, "EWS": 12, "Minority": 14, "OC": 16,
               "SC-1": 18, "SC-2": 20, "SC-3": 22, "ST": 24}
    with pdfplumber.open(SRC / "ntruhs_neet_mbbs_2025_phase3.pdf") as pdf:
        ranks, colleges = (pdf.pages[i].extract_tables()[0] for i in (0, 1))
    names = {clean(r[1]): clean(r[2]) for r in colleges if clean(r[0]).isdigit()}
    area, totals, worst, seen = None, {}, {}, set()
    for row in ranks:
        label = clean(row[0])
        if label in ("AU", "SVU", "SWI"):
            area = label
        elif label[:4] not in names:
            continue
        for category, i in columns.items():
            cell = clean(row[i])
            if not cell:
                continue
            assert cell.isdigit(), row
            if label == area:
                totals[area, category] = int(cell)
                continue
            worst[area, category] = max(worst.get((area, category), 0), int(cell))
            seen.add(label[:4])
            college, _, place = names[label[:4]].partition(", ")
            # The one statewide college has separate rows for each area
            region = clean(label.split("-")[1]) if "-" in label else area
            yield {"exam": "NEET", "exam_label": "NEET UG MBBS (Andhra Pradesh)", "year": 2025, "round": "Phase 3",
                   "college_code": label[:4], "college": college, "place": place, "course_code": "MBBS",
                   "course": "MBBS", "region": region, "category": category, "gender": "Any",
                   "closing_rank": int(cell)}
    assert seen == set(names), "a college was missed"
    # The PDF prints the last rank of each area. It must equal the largest rank of its colleges.
    assert totals == worst, {k: (v, worst.get(k)) for k, v in totals.items() if worst.get(k) != v}


if __name__ == "__main__":
    for fn, name in ((neet, "neet_ap_mbbs_2025.csv"), (eapcet, "eamcet_ap_2024.csv"), (pgcet, "pgcet_karnataka_mtech_2025.csv")):
        rows = list(fn())
        with open(ROOT / name, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, FIELDS)
            writer.writeheader()
            writer.writerows(rows)
        print(name, len(rows), "ranks,", len({r["college_code"] for r in rows}), "colleges")

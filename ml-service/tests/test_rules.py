"""SOP analysis and exam check. These need no trained model."""

import csv

import pytest

from app.exams import ROOT, Cutoffs, band
from app.sop import analyse

STRONG = """My interest in machine learning began in 2023, when my team built a crop disease detector for farmers near Guntur.
I was fascinated that 4,000 leaf photographs could teach a small network to beat our own guesses. The model reached 91% accuracy,
and we tested it with 12 farmers. I studied Computer Science and Engineering as an undergraduate at Vignan University. Courses in
Linear Algebra, Probability and Operating Systems gave me the base for this work. In my third year I worked as an intern at
Infosys, where I designed a Python service that cut report time from 40 minutes to 6. I also led a research project with
Dr. Rao on compressing networks for phones, and our paper was accepted at a student conference in Hyderabad. The experiment that
failed taught me the most: our first dataset had duplicate images, so the early results were wrong and we had to start again.
I want to join your department because of its focus on efficient learning. Professor Lee and the Edge AI research group work on
the exact problem I met in the field: running accurate models on cheap devices. The program also offers an elective in Embedded
Systems, which I have not been able to study so far. My short-term goal is to become an engineer who ships models that run
without the internet. In the long term I plan to return to Andhra Pradesh and start a company for farm diagnostics. I hope to
work with agricultural colleges there, because they already have the trust of growers. A master's degree would give me the
theory and the research practice that I still lack, and I am ready to put in the work that it needs."""


def test_strong_statement_beats_weak_one():
    weak = "I want to study in your university because it is good. " * 8
    assert analyse(STRONG)["rating"] == 3.5  # the most that a text under 300 words can get
    assert analyse(weak)["rating"] <= 2.5


def test_repeating_keywords_does_not_earn_a_high_rating():
    stuffed = "My research project motivation and career goals fit your program faculty and coursework. " * 60
    assert analyse(stuffed)["rating"] <= 2


def test_missing_theme_is_reported():
    text = STRONG.replace("Professor", "Someone")
    without_goals = " ".join(s for s in text.split(". ") if "goal" not in s and "plan to" not in s and "hope to" not in s)
    result = analyse(without_goals)
    assert next(t for t in result["themes"] if t["key"] == "goals")["covered"] < 1
    assert any("after the degree" in tip for tip in result["improvements"])


def test_short_text_is_refused():
    with pytest.raises(ValueError):
        analyse("Too short.")


def test_bands():
    assert [band(r, 10000) for r in (8000, 10000, 10900, 12000)] == ["comfortable", "within", "close", "beyond"]


@pytest.fixture(scope="module")
def cutoffs():
    return Cutoffs()


def test_known_official_rank(cutoffs):
    # First row of the official PDF: Adarsh College of Engineering, Civil, OC Boys = 146103
    result = cutoffs.check("EAMCET", 146103, "OC", "Boys", "AU", "Civil Engineering", "ACEE")
    assert result["total"] == 1
    assert result["results"][0]["closing_rank"] == 146103
    assert result["results"][0]["band"] == "within"


def test_worse_rank_never_opens_more_seats(cutoffs):
    open_seats = lambda rank: cutoffs.check("EAMCET", rank, "OC", "Girls")["total"]
    assert open_seats(1000) >= open_seats(50000) >= open_seats(150000) > 0


def test_pgcet_has_no_gender_split(cutoffs):
    assert cutoffs.check("PGCET", 100, "GM", "Girls")["total"] == cutoffs.check("PGCET", 100, "GM")["total"] > 0


def test_known_neet_rank(cutoffs):
    # Guntur Medical College, OC = 25835 in the official PDF
    result = cutoffs.check("NEET", 25000, "OC", college="Guntur Medical")
    assert [r["closing_rank"] for r in result["results"]] == [25835]


def test_unknown_category_is_refused(cutoffs):
    with pytest.raises(ValueError):
        cutoffs.check("EAMCET", 5000, "XYZ")


def test_every_rank_is_positive():
    for path in ROOT.glob("*.csv"):
        with open(path, newline="", encoding="utf-8") as fh:
            assert all(int(r["closing_rank"]) > 0 and r["college"] for r in csv.DictReader(fh)), path.name

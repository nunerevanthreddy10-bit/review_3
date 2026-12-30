"""Suggests a 1 to 5 rating for a Statement of Purpose, with reasons.

There is no public set of SOPs that experts have rated, so nothing here is trained.
It is rule-based text analysis: the text is split into sentences and words, each
quality is measured, and the measurements are added up. Every point can be traced to
something in the text. It cannot judge truth, originality or how moving the essay is.
"""

import re

THEMES = {
    "motivation": ("Why this subject", 1.0, r"""motivat\w+|inspir\w+|passion\w*|curio\w+|fascinat\w+|interest\w*
        |drawn to|sparked|driven|intrigu\w+"""),
    "academics": ("Academic background", 1.0, r"""bachelor\w*|undergraduate|degree|b\.?\s?tech|coursework|courses?|cgpa|gpa
        |semester|curriculum|studied|thesis|university where i|college"""),
    "experience": ("Projects, research or work", 1.5, r"""research\w*|projects?|intern\w*|publish\w*|paper|developed|built
        |designed|implemented|experiment\w*|worked (?:as|on|at|with)|led|laborator\w+|dataset|hackathon"""),
    "goals": ("Career goals", 1.0, r"""goals?|aspir\w+|career|long[- ]term|short[- ]term|in the future|ambition|aim to
        |plan to|hope to|intend to|become an?"""),
    "fit": ("Why this programme", 1.5, r"""faculty|professors?|prof\.|your (?:university|program\w*|department|school|institute)
        |curriculum at|research group|the program\w*|electives?|speciali[sz]ation|lab at|labs? (?:of|led)"""),
}
THEMES = {k: (label, weight, re.compile(pattern, re.I | re.X)) for k, (label, weight, pattern) in THEMES.items()}

TIPS = {
    "motivation": "Say what drew you to this subject, using one real moment or problem.",
    "academics": "Mention the courses or academic work that prepared you.",
    "experience": "Describe a project, internship or research task: what you did and what came of it.",
    "goals": "State what you want to do after the degree, in the short and long term.",
    "fit": "Name what this programme offers you, such as a professor, lab or elective.",
}

CLICHES = ["since childhood", "since my childhood", "from a young age", "ever since i was", "dream come true",
           "world-class", "world class", "esteemed university", "esteemed institution", "prestigious university",
           "think outside the box", "leave no stone unturned", "jack of all trades", "in today's world",
           "ever-changing world", "ever-evolving"]

WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*")


def _between(value, low, high):
    """0 at `low`, 1 at `high`, straight line in between."""
    return min(max((value - low) / (high - low), 0.0), 1.0)


def analyse(text: str) -> dict:
    text = re.sub(r"[ \t]+", " ", text.strip())
    words = WORD.findall(text)
    count = len(words)
    if count < 50:
        raise ValueError("Paste at least 50 words so the statement can be analysed.")
    sentences = [s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if WORD.search(s)]
    lower = text.lower()

    # A theme counts as covered when it appears in two sentences, and half covered in one.
    themes, covered = [], 0.0
    for key, (label, weight, pattern) in THEMES.items():
        hits = sum(1 for s in sentences if pattern.search(s))
        level = min(hits / 2, 1.0)
        covered += weight * level
        themes.append({"key": key, "label": label, "covered": level})
    content = covered / sum(weight for _, weight, _ in THEMES.values())

    length = _between(count, 100, 500) if count <= 1200 else 1 - 0.5 * _between(count, 1200, 2000)
    average = count / len(sentences)
    clarity = _between(average, 5, 12) if average < 12 else 1 - _between(average, 28, 45)
    # Share of different words within windows of 100, so long texts are not punished.
    windows = [words[i:i + 100] for i in range(0, max(count - 99, 1), 50)]
    variety_raw = sum(len({w.lower() for w in win}) / len(win) for win in windows) / len(windows)
    variety = _between(variety_raw, 0.40, 0.68)
    # Numbers, acronyms and names in the middle of a sentence are signs of specific detail.
    details = len(re.findall(r"\b\d[\d.,%]*", text)) + len(re.findall(r"(?<=[a-z,;] )[A-Z][A-Za-z]+", text))
    detail = _between(100 * details / count, 0.5, 3.5)
    cliches = [c for c in CLICHES if c in lower]

    score = 0.45 * content + 0.20 * length + 0.15 * detail + 0.10 * clarity + 0.10 * variety
    score -= min(0.03 * len(cliches), 0.09)
    rating = 1 + 4 * min(max(score, 0.0), 1.0)
    if count < 150:
        rating = min(rating, 2.5)
    elif count < 300:
        rating = min(rating, 3.5)
    if variety_raw < 0.35:  # the same words repeated over and over
        rating = min(rating, 2.0)
    rating = round(rating * 2) / 2

    strengths, improvements = [], []
    for theme in themes:
        if theme["covered"] == 1:
            strengths.append(f"{theme['label']} is covered.")
        else:
            improvements.append(TIPS[theme["key"]])
    if count < 500:
        improvements.append(f"It has {count} words. Most programmes expect about 500 to 1,000.")
    elif count > 1200:
        improvements.append(f"It has {count} words. Try to cut it to about 1,000.")
    else:
        strengths.append(f"The length is suitable ({count} words).")
    if detail >= 0.6:
        strengths.append("It uses specific names and numbers.")
    else:
        improvements.append("Add specifics: tools used, results in numbers, names of courses or people.")
    if average > 28:
        improvements.append(f"Sentences average {average:.0f} words. Shorter ones are easier to follow.")
    if variety_raw < 0.5:
        improvements.append("Many words are repeated. Vary the wording.")
    if cliches:
        improvements.append("Replace common phrases such as: " + ", ".join(f"“{c}”" for c in cliches[:3]) + ".")

    return {
        "rating": rating,
        "words": count,
        "sentences": len(sentences),
        "themes": themes,
        "measures": [
            {"label": "Content", "score": round(content, 3)},
            {"label": "Length", "score": round(length, 3)},
            {"label": "Specific detail", "score": round(detail, 3)},
            {"label": "Sentence clarity", "score": round(clarity, 3)},
            {"label": "Word variety", "score": round(variety, 3)},
        ],
        "strengths": strengths,
        "improvements": improvements,
    }

"""The seven inputs, in the order every model expects them."""

FEATURES = ["gre", "toefl", "university_rating", "sop", "lor", "cgpa", "research"]

LABELS = {
    "gre": "GRE score",
    "toefl": "TOEFL score",
    "university_rating": "University rating",
    "sop": "SOP rating",
    "lor": "LOR rating",
    "cgpa": "CGPA",
    "research": "Research experience",
}

# Column names in Admission_Predict_Ver1.1.csv (after trimming spaces)
CSV_COLUMNS = {
    "GRE Score": "gre",
    "TOEFL Score": "toefl",
    "University Rating": "university_rating",
    "SOP": "sop",
    "LOR": "lor",
    "CGPA": "cgpa",
    "Research": "research",
    "Chance of Admit": "chance",
}

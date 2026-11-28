"""Compatibility layer. The real work now lives in cv_analyzer.py (understanding a CV) and recommender.py (job titles).
Kept so older code and notes that import cv_parser keep working."""
from pypdf import PdfReader

import cv_analyzer
import recommender


def extract_text(source):
    """source: a file path or a file-like object."""
    return "\n".join((p.extract_text() or "") for p in PdfReader(source).pages)


def extract_skills(text):
    return cv_analyzer.analyze(text)["skills"]


def suggest_titles(text, skills=None, today=None, limit=14):
    return [{"title": r["title"], "why": r["why"]} for r in recommender.recommend(cv_analyzer.analyze(text, today=today), limit)]

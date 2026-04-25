import re
from typing import Dict, Any, List
from .chapter_data import CHAPTERS

def _score_text(text: str, keywords: List[str]) -> int:
    text_l = text.lower()
    score = 0
    for kw in keywords:
        # Try exact word boundary match first
        pattern = r"\b" + re.escape(kw.lower()) + r"\b"
        hits = len(re.findall(pattern, text_l))
        
        # If no word boundary match, try substring match (for cases with punctuation)
        if hits == 0:
            pattern = re.escape(kw.lower())
            hits = len(re.findall(pattern, text_l))
            # Reduce weight for substring matches to avoid false positives
            if hits:
                # Give less weight to very short keywords in substring matches
                weight = 0.3 if len(kw) <= 3 else 0.5
                score += hits * weight
        else:
            # Multi-word keywords get higher weight
            word_count = len(kw.split())
            if word_count >= 3:
                score += hits * 5  # Very high weight for 3+ word phrases
            elif word_count == 2:
                score += hits * 3  # High weight for 2-word phrases
            else:
                score += hits * 1  # Normal weight for single words
    return int(score)

def classify_question(question_text: str) -> Dict[str, Any]:
    raw_scores = {}
    for chapter, info in CHAPTERS.items():
        raw_scores[chapter] = _score_text(question_text, info["keywords"])
    
    max_score = max(raw_scores.values()) if raw_scores else 0
    
    if max_score == 0:
        return {
            "primary_chapter": "Unclassified",
            "secondary_chapter": None,
            "confidence": 0,
            "scores": raw_scores
        }
    
    # Find the primary chapter with the highest score
    primary_chapter = max(raw_scores, key=raw_scores.get)
    
    # Calculate confidence based on the ratio of primary score to total score
    total_score = sum(raw_scores.values())
    if total_score == 0:
        confidence = 0
    else:
        confidence = int((raw_scores[primary_chapter] / total_score) * 100)
    
    # Secondary chapter: second highest score that's at least 30% of primary
    sorted_scores = sorted(raw_scores.items(), key=lambda x: x[1], reverse=True)
    secondary_chapter = None
    if len(sorted_scores) > 1:
        second_ch, second_score = sorted_scores[1]
        if second_score >= raw_scores[primary_chapter] * 0.3:
            secondary_chapter = second_ch
    
    return {
        "primary_chapter": primary_chapter,
        "secondary_chapter": secondary_chapter,
        "confidence": confidence,
        "scores": raw_scores
    }

def classify_all(questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    results = []
    for q in questions:
        c = classify_question(q["text"])
        enriched = {**q, **c}
        results.append(enriched)
    return results

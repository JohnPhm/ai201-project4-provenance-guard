def combine_confidence(llm_score: float, stylometric_score: float) -> float:
    """Weighted combination per planning.md.
    ASSUMPTION: weighting Signal 1 (LLM judgment) higher than Signal 2 (heuristics),
    since Groq's contextual judgment is generally more reliable than surface stats.
    Adjust weights here if your planning.md specifies different ones."""
    LLM_WEIGHT = 0.7
    STYLOMETRIC_WEIGHT = 0.3
    combined = (llm_score * LLM_WEIGHT) + (stylometric_score * STYLOMETRIC_WEIGHT)
    return max(0.0, min(1.0, combined))

def label_from_confidence(confidence: float) -> str:
    if confidence >= 0.66:
        return "Likely AI-generated"
    if confidence <= 0.33:
        return "Likely human-written"
    return "Uncertain"
import re

_INFORMAL_MARKERS = {
    "like", "honestly", "so", "ok", "okay", "lol", "yeah", "gonna",
    "wanna", "kinda", "sorta", "tbh", "idk", "probably", "well",
}
_CONTRACTION_PATTERN = re.compile(r"\b\w+'(t|s|re|ve|ll|d|m)\b", re.IGNORECASE)

def _split_sentences(text: str) -> list:
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s for s in sentences if s.strip()]

def _sentence_length_variance_score(sentences: list) -> float:
    """Low variance in sentence length -> more AI-like. Returns 0-1 (1 = AI-like)."""
    lengths = [len(s.split()) for s in sentences]
    if len(lengths) < 2:
        return 0.5  # not enough data, stay neutral
    mean_len = sum(lengths) / len(lengths)
    if mean_len == 0:
        return 0.5
    variance = sum((l - mean_len) ** 2 for l in lengths) / len(lengths)
    std_dev = variance ** 0.5
    cv = std_dev / mean_len  # coefficient of variation

    # Low CV (uniform sentences) -> high AI score. Calibrate against your own samples.
    LOW_CV, HIGH_CV = 0.15, 0.70
    if cv <= LOW_CV:
        return 1.0
    if cv >= HIGH_CV:
        return 0.0
    return 1.0 - ((cv - LOW_CV) / (HIGH_CV - LOW_CV))

def _type_token_ratio_score(text: str) -> float:
    words = re.findall(r"[a-zA-Z']+", text.lower())
    if len(words) < 5:
        return 0.5
    ttr = len(set(words)) / len(words)

    LOW_TTR, HIGH_TTR = 0.55, 0.95  # was 0.85 — push ceiling higher so short
                                     # technical passages don't auto-max
    if ttr <= LOW_TTR:
        return 0.0
    if ttr >= HIGH_TTR:
        return 1.0
    return (ttr - LOW_TTR) / (HIGH_TTR - LOW_TTR)

def _informality_score(text: str) -> float:
    words = re.findall(r"[a-zA-Z']+", text.lower())
    if not words:
        return 0.5
    contraction_count = len(_CONTRACTION_PATTERN.findall(text))
    informal_word_count = sum(1 for w in words if w in _INFORMAL_MARKERS)
    informal_density = (contraction_count + informal_word_count) / len(words)

    if informal_density > 0:
        # Presence of informal markers IS strong evidence of human writing
        MAX_DENSITY = 0.08
        return max(0.0, 1.0 - min(informal_density / MAX_DENSITY, 1.0))
    else:
        # Absence of informal markers is only weak evidence of AI —
        # formal human writing looks identical to this heuristic.
        return 0.6  # was 1.0

def compute_stylometric_signal(text: str) -> dict:
    """Signal 2: pure-Python stylometric heuristics.
    Returns {"score": float 0-1 (1=likely AI), "metrics": {...}}"""
    sentences = _split_sentences(text)

    variance_score = _sentence_length_variance_score(sentences)
    ttr_score = _type_token_ratio_score(text)
    informality_score = _informality_score(text)

    # Equal-weighted average of the three sub-metrics
    combined = (variance_score + ttr_score + informality_score) / 3

    return {
        "score": combined,
        "metrics": {
            "sentence_variance_score": round(variance_score, 4),
            "ttr_score": round(ttr_score, 4),
            "informality_score": round(informality_score, 4),
        },
    }

if __name__ == "__main__":
    samples = {
        "ai": "Artificial intelligence represents a transformative paradigm shift in modern society. It is important to note that while the benefits of AI are numerous, it is equally essential to consider the ethical implications. Furthermore, stakeholders across various sectors must collaborate to ensure responsible deployment.",
        "human": "ok so i finally tried that new ramen place downtown and honestly? the broth was fine but they put WAY too much sodium in it and i was thirsty for like three hours after. my friend got the spicy version and said it was better. probably won't go back unless someone drags me there",
    }
    for label, text in samples.items():
        print(label, compute_stylometric_signal(text))
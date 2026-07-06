from detection import compute_llm_signal
from stylometric import compute_stylometric_signal
from scoring import combine_confidence, label_from_confidence

TEST_CASES = {
    "clearly_ai": "Artificial intelligence represents a transformative paradigm shift in modern society. It is important to note that while the benefits of AI are numerous, it is equally essential to consider the ethical implications. Furthermore, stakeholders across various sectors must collaborate to ensure responsible deployment.",
    "clearly_human": "ok so i finally tried that new ramen place downtown and honestly? the broth was fine but they put WAY too much sodium in it and i was thirsty for like three hours after. my friend got the spicy version and said it was better. probably won't go back unless someone drags me there",
    "borderline_formal_human": "The relationship between monetary policy and asset price inflation has been extensively studied in the literature. Central banks face a fundamental tension between their mandate for price stability and the unintended consequences of prolonged low interest rates on equity and real estate valuations.",
    "borderline_edited_ai": "I've been thinking a lot about remote work lately. There are genuine tradeoffs -- flexibility and no commute on one side, isolation and blurred work-life boundaries on the other. Studies show productivity varies widely by individual and role type.",
}

for name, text in TEST_CASES.items():
    s1 = compute_llm_signal(text)
    s2 = compute_stylometric_signal(text)
    confidence = combine_confidence(s1["score"], s2["score"])
    label = label_from_confidence(confidence)

    print(f"\n=== {name} ===")
    print(f"  signal1 (llm):         {s1['score']:.3f}  ({s1['reasoning']})")
    print(f"  signal2 (stylometric): {s2['score']:.3f}  {s2['metrics']}")
    print(f"  combined confidence:   {confidence:.3f}")
    print(f"  label:                 {label}")
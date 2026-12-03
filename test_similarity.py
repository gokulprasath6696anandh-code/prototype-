from campuspulse.similarity import find_similar, similarity_score


def test_identical_text_scores_high():
    assert similarity_score("Wi-Fi down in lab", "Wi-Fi down in lab") > 0.9


def test_unrelated_text_scores_low():
    assert similarity_score("Projector broken", "Garbage near the cafeteria") < 0.2


def test_find_similar_returns_related_complaints_only():
    candidates = [
        {"id": 1, "reference": "CP-1", "title": "Wi-Fi not working in AI lab",
         "description": "Internet is down in the AI lab since morning.",
         "location": "Computer & AI Labs", "status": "Pending"},
        {"id": 2, "reference": "CP-2", "title": "Garbage near canteen",
         "description": "Dustbin is overflowing.", "location": "Cafeteria", "status": "Resolved"},
    ]
    matches = find_similar("Wi-Fi down in AI lab", "The internet is not working in the AI lab.",
                           "Computer & AI Labs", candidates)
    assert [m.id for m in matches] == [1]
    assert matches[0].same_location is True
    assert "same location" in matches[0].reason


def test_find_similar_handles_empty_candidates():
    assert find_similar("anything", "at all", "", []) == []

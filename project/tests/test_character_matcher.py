from __future__ import annotations

import itertools
from collections import Counter

import pytest

from src.character_matcher import calculate_similarity, rank_characters
from src.data_loader import load_characters, load_questions
from src.scoring import calculate_feature_scores


def _sample_scores() -> dict[str, float]:
    questions = load_questions()
    answers = [question["options"][0]["id"] for question in questions["questions"]]
    return calculate_feature_scores(questions, answers)


def test_all_six_characters_are_ranked() -> None:
    rankings = rank_characters(_sample_scores(), load_characters())
    assert len(rankings) == 6
    assert len({item["id"] for item in rankings}) == 6


def test_ranking_is_descending_and_similarity_in_range() -> None:
    rankings = rank_characters(_sample_scores(), load_characters())
    similarities = [item["similarity"] for item in rankings]
    assert similarities == sorted(similarities, reverse=True)
    assert all(0 <= value <= 100 for value in similarities)


def test_identical_vectors_have_full_similarity() -> None:
    vector = {feature: 60.0 for feature in ["情感表達", "家族責任", "自我保護", "現實判斷", "規範挑戰"]}
    assert calculate_similarity(vector, vector) == 100.0


def test_character_ranking_is_deterministic() -> None:
    scores = _sample_scores()
    characters = load_characters()
    assert rank_characters(scores, characters) == rank_characters(scores, characters)


@pytest.mark.parametrize(
    ("expected_character", "answer_letters"),
    [
        ("lin_daiyu", "BAACDCDB"),
        ("xue_baochai", "DCCABBCC"),
        ("jia_baoyu", "AABADADA"),
        ("jia_tanchun", "ABBBDBBD"),
        ("wang_xifeng", "CBDDCDAB"),
        ("shi_xiangyun", "BBACAACB"),
    ],
)
def test_each_character_has_a_reproducible_top_match(
    expected_character: str, answer_letters: str
) -> None:
    questions = load_questions()
    answers = [
        questions["questions"][index]["options"][ord(letter) - ord("A")]["id"]
        for index, letter in enumerate(answer_letters)
    ]
    scores = calculate_feature_scores(questions, answers)
    rankings = rank_characters(scores, load_characters())
    assert rankings[0]["id"] == expected_character


def test_character_top_match_distribution_is_reasonably_balanced() -> None:
    """完整枚舉問卷答案，避免某一人物再次壟斷配對結果。"""
    questions = load_questions()
    characters = load_characters()
    counts: Counter[str] = Counter()

    for choices in itertools.product(range(4), repeat=len(questions["questions"])):
        answers = [
            questions["questions"][index]["options"][choice]["id"]
            for index, choice in enumerate(choices)
        ]
        scores = calculate_feature_scores(questions, answers)
        counts[rank_characters(scores, characters)[0]["id"]] += 1

    total = 4 ** len(questions["questions"])
    assert sum(counts.values()) == total
    assert set(counts) == {character["id"] for character in characters["characters"]}
    assert all(0.10 <= count / total <= 0.25 for count in counts.values())


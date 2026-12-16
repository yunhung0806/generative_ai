from __future__ import annotations

import pytest

from src.data_loader import load_all_data, load_characters, load_questions, load_story
from src.scoring import FEATURES, calculate_feature_scores, derive_action_style


def test_all_json_files_load_and_validate() -> None:
    questions, characters, story = load_all_data()
    assert len(questions["questions"]) == 8
    assert len(characters["characters"]) == 6
    assert len(story["scenes"]) == 7
    assert load_questions() == questions
    assert load_characters() == characters
    assert load_story() == story


def test_questionnaire_scores_are_correct_and_in_range() -> None:
    data = load_questions()
    answers = [question["options"][0]["id"] for question in data["questions"]]
    scores = calculate_feature_scores(data, answers)

    expected_emotion = round(
        sum(question["options"][0]["scores"]["情感表達"] for question in data["questions"])
        / 8
        / 5
        * 100,
        1,
    )
    assert scores["情感表達"] == expected_emotion
    assert set(scores) == set(FEATURES)
    assert all(0 <= value <= 100 for value in scores.values())


def test_blank_answer_is_rejected() -> None:
    data = load_questions()
    answers = [question["options"][0]["id"] for question in data["questions"]]
    answers[3] = None
    with pytest.raises(ValueError, match="尚未回答第 4 題"):
        calculate_feature_scores(data, answers)


def test_scoring_is_deterministic() -> None:
    data = load_questions()
    answers = [question["options"][1]["id"] for question in data["questions"]]
    first = calculate_feature_scores(data, answers)
    second = calculate_feature_scores(data, answers)
    assert first == second
    assert derive_action_style(first) == derive_action_style(second)


from __future__ import annotations

import pytest

from src.data_loader import load_characters, load_questions
from src.ui_flow import (
    blank_answers,
    evaluate_answers,
    next_question,
    previous_question,
    question_view,
)


def test_single_question_view_comes_from_json() -> None:
    questions = load_questions()
    answers = blank_answers(8)
    view = question_view(questions, 0, answers)
    assert view["progress"] == "第 1／8 題"
    assert view["text"] == questions["questions"][0]["text"]
    assert len(view["choices"]) == 4
    assert view["value"] is None


def test_next_requires_answer_and_previous_preserves_it() -> None:
    questions = load_questions()
    answers = blank_answers(8)
    with pytest.raises(ValueError, match="請先選擇"):
        next_question(questions, answers, 0, None)

    selected = questions["questions"][0]["options"][2]["id"]
    index, answers = next_question(questions, answers, 0, selected)
    assert index == 1
    index, answers = previous_question(answers, index, None)
    assert index == 0
    assert question_view(questions, index, answers)["value"] == selected


def test_evaluation_happens_with_complete_answers() -> None:
    questions = load_questions()
    answers = [question["options"][0]["id"] for question in questions["questions"]]
    result = evaluate_answers(questions, load_characters(), answers)
    assert len(result["scores"]) == 5
    assert len(result["rankings"]) == 6
    assert result["style"]


def test_new_run_clears_all_old_answers() -> None:
    first = blank_answers(8)
    first[0] = "temporary"
    second = blank_answers(8)
    assert second == [None] * 8

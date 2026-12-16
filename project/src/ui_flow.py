"""多場景介面的純 Python 流程狀態，與 Gradio 元件解耦。"""

from __future__ import annotations

from typing import Any, Sequence

from .character_matcher import rank_characters
from .scoring import calculate_feature_scores, derive_action_style


def blank_answers(question_count: int) -> list[str | None]:
    if question_count <= 0:
        raise ValueError("問卷必須至少包含一題。")
    return [None] * question_count


def question_view(
    questions_data: dict[str, Any], index: int, answers: Sequence[str | None]
) -> dict[str, Any]:
    """取得單題顯示資料，選項仍完全來自既有 JSON。"""
    questions = questions_data["questions"]
    if not 0 <= index < len(questions):
        raise ValueError("問卷題號超出範圍。")
    if len(answers) != len(questions):
        raise ValueError("暫存答案數量與題目數量不一致。")
    question = questions[index]
    return {
        "progress": f"第 {index + 1}／{len(questions)} 題",
        "text": question["text"],
        "choices": [(option["label"], option["id"]) for option in question["options"]],
        "value": answers[index],
        "is_first": index == 0,
        "is_last": index == len(questions) - 1,
    }


def save_answer(
    answers: Sequence[str | None], index: int, choice: str | None, *, required: bool
) -> list[str | None]:
    """以複本保存答案，避免 Gradio State 內容被原地修改。"""
    if not 0 <= index < len(answers):
        raise ValueError("問卷題號超出範圍。")
    if required and not choice:
        raise ValueError("請先選擇一個答案，才能繼續。")
    updated = list(answers)
    if choice:
        updated[index] = choice
    return updated


def next_question(
    questions_data: dict[str, Any], answers: Sequence[str | None], index: int, choice: str | None
) -> tuple[int, list[str | None]]:
    if choice not in {option["id"] for option in questions_data["questions"][index]["options"]}:
        raise ValueError("請先選擇一個回應，再繼續下一題。")
    updated = save_answer(answers, index, choice, required=True)
    if index >= len(questions_data["questions"]) - 1:
        raise ValueError("目前已是最後一題。")
    return index + 1, updated


def previous_question(
    answers: Sequence[str | None], index: int, choice: str | None
) -> tuple[int, list[str | None]]:
    updated = save_answer(answers, index, choice, required=False)
    return max(0, index - 1), updated


def missing_questions(questions_data: dict[str, Any], answers: Sequence[str | None]) -> list[int]:
    return [
        number for number, question in enumerate(questions_data["questions"], 1)
        if number > len(answers) or answers[number - 1] not in {o["id"] for o in question["options"]}
    ]


def require_complete(questions_data: dict[str, Any], answers: Sequence[str | None]) -> None:
    missing = missing_questions(questions_data, answers)
    if missing:
        raise ValueError("請先完成" + "、".join(f"第 {n} 題" for n in missing) + "。")


def evaluate_answers(
    questions_data: dict[str, Any],
    characters_data: dict[str, Any],
    answers: Sequence[str | None],
) -> dict[str, Any]:
    """完成問卷後才執行特徵計分與人物配對。"""
    require_complete(questions_data, answers)
    scores = calculate_feature_scores(questions_data, answers)
    style, style_description, style_scores = derive_action_style(scores)
    return {
        "scores": scores,
        "style": style,
        "style_description": style_description,
        "style_scores": style_scores,
        "rankings": rank_characters(scores, characters_data),
    }


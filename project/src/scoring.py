"""問卷計分與行動風格推估。"""

from __future__ import annotations

from typing import Any, Sequence


FEATURES = ["情感表達", "家族責任", "自我保護", "現實判斷", "規範挑戰"]

STYLE_DESCRIPTIONS = {
    "情感維護型": "傾向先照顧關係中的感受與信任，願意讓重要的人知道自己的立場。",
    "謹慎觀察型": "傾向先蒐集線索、觀察局勢，再決定何時與如何行動。",
    "現實協調型": "傾向在責任、資源與各方期待間尋找可執行的折衷。",
    "自我保護型": "傾向先維持安全與界線，避免在資訊不足時承擔過高風險。",
    "規範挑戰型": "傾向在規範與個人價值衝突時，提出質疑或採取改變。",
}


def calculate_feature_scores(
    questions_data: dict[str, Any], answers: Sequence[str | None]
) -> dict[str, float]:
    """依選項分數計算五項特徵的 0～100 平均分數。"""
    questions = questions_data.get("questions", [])
    if len(answers) != len(questions):
        raise ValueError(f"需要回答 {len(questions)} 題，目前收到 {len(answers)} 題。")
    if any(answer is None or str(answer).strip() == "" for answer in answers):
        missing = [str(index + 1) for index, answer in enumerate(answers) if not answer]
        raise ValueError(f"請完成所有題目；尚未回答第 {', '.join(missing)} 題。")

    totals = dict.fromkeys(FEATURES, 0.0)
    for question, answer in zip(questions, answers, strict=True):
        selected = next(
            (option for option in question["options"] if option["id"] == answer),
            None,
        )
        if selected is None:
            raise ValueError(f"題目 {question['id']} 收到不存在的選項：{answer}")
        for feature in FEATURES:
            totals[feature] += float(selected["scores"][feature])

    count = len(questions)
    return {
        feature: round((totals[feature] / count) / 5 * 100, 1)
        for feature in FEATURES
    }


def derive_action_style(scores: dict[str, float]) -> tuple[str, str, dict[str, float]]:
    """以可解釋的加權規則推估主要行動風格。"""
    missing = [feature for feature in FEATURES if feature not in scores]
    if missing:
        raise ValueError(f"缺少特徵分數：{', '.join(missing)}")

    style_scores = {
        "情感維護型": 0.7 * scores["情感表達"] + 0.3 * scores["家族責任"],
        "謹慎觀察型": 0.55 * scores["現實判斷"] + 0.45 * scores["自我保護"],
        "現實協調型": 0.55 * scores["家族責任"] + 0.45 * scores["現實判斷"],
        "自我保護型": 0.75 * scores["自我保護"] + 0.25 * scores["現實判斷"],
        "規範挑戰型": 0.7 * scores["規範挑戰"] + 0.3 * scores["情感表達"],
    }
    rounded = {name: round(value, 1) for name, value in style_scores.items()}
    # dict 保留插入順序，因此同分時結果仍固定且可重現。
    style = max(rounded, key=rounded.get)  # type: ignore[arg-type]
    return style, STYLE_DESCRIPTIONS[style], rounded


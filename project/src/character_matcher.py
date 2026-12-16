"""以歐氏距離進行可重現、可解釋的人物特徵配對。"""

from __future__ import annotations

import math
from typing import Any

from .scoring import FEATURES


def character_features_as_percent(character: dict[str, Any]) -> dict[str, float]:
    return {
        feature: round(float(character["features"][feature]) / 5 * 100, 1)
        for feature in FEATURES
    }


def calculate_similarity(
    user_scores: dict[str, float], character_scores: dict[str, float]
) -> float:
    """使用正規化歐氏距離，回傳 0～100 的相似度。"""
    squared_distance = sum(
        (user_scores[feature] - character_scores[feature]) ** 2
        for feature in FEATURES
    )
    distance = math.sqrt(squared_distance)
    maximum_distance = math.sqrt(len(FEATURES) * (100**2))
    similarity = 100 - (distance / maximum_distance * 100)
    return round(max(0.0, min(100.0, similarity)), 1)


def rank_characters(
    user_scores: dict[str, float], characters_data: dict[str, Any]
) -> list[dict[str, Any]]:
    """比較全部人物，依相似度由高到低排序。"""
    rankings: list[dict[str, Any]] = []
    for character in characters_data.get("characters", []):
        percent_scores = character_features_as_percent(character)
        differences = {
            feature: round(abs(user_scores[feature] - percent_scores[feature]), 1)
            for feature in FEATURES
        }
        sorted_differences = sorted(differences.items(), key=lambda item: (item[1], item[0]))
        rankings.append(
            {
                "id": character["id"],
                "name": character["name"],
                "similarity": calculate_similarity(user_scores, percent_scores),
                "feature_scores": percent_scores,
                "differences": differences,
                "most_similar": sorted_differences[:2],
                "most_different": sorted(differences.items(), key=lambda item: (-item[1], item[0]))[:2],
            }
        )
    return sorted(rankings, key=lambda item: (-item["similarity"], item["name"]))


def find_character(characters_data: dict[str, Any], character_id: str) -> dict[str, Any]:
    for character in characters_data.get("characters", []):
        if character["id"] == character_id:
            return character
    raise ValueError(f"找不到人物：{character_id}")


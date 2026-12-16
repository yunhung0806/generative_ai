"""讀取並驗證 MVP 使用的 JSON 靜態資料。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
REQUIRED_FEATURES = ["情感表達", "家族責任", "自我保護", "現實判斷", "規範挑戰"]


class DataValidationError(ValueError):
    """資料檔結構不符合系統需求。"""


def load_json(filename: str) -> dict[str, Any]:
    """從 data 目錄載入 JSON，並提供容易理解的錯誤訊息。"""
    path = DATA_DIR / filename
    if not path.is_file():
        raise FileNotFoundError(f"找不到資料檔：{path}")

    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except json.JSONDecodeError as exc:
        raise DataValidationError(f"{filename} 不是有效的 JSON：{exc}") from exc

    if not isinstance(data, dict):
        raise DataValidationError(f"{filename} 的最外層必須是 JSON 物件。")
    return data


def _validate_feature_scores(scores: Any, location: str) -> None:
    if not isinstance(scores, dict) or set(scores) != set(REQUIRED_FEATURES):
        raise DataValidationError(f"{location} 必須包含完整的五項特徵。")
    for feature, value in scores.items():
        if not isinstance(value, (int, float)) or not 0 <= value <= 5:
            raise DataValidationError(f"{location} 的「{feature}」必須介於 0～5。")


def load_questions() -> dict[str, Any]:
    data = load_json("questions.json")
    questions = data.get("questions")
    if not isinstance(questions, list) or len(questions) != 8:
        raise DataValidationError("questions.json 必須包含 8 題。")

    question_ids: set[str] = set()
    option_ids: set[str] = set()
    for question in questions:
        question_id = question.get("id")
        if not question_id or question_id in question_ids:
            raise DataValidationError("每一題都必須有不重複的 id。")
        question_ids.add(question_id)
        options = question.get("options")
        if not isinstance(options, list) or len(options) != 4:
            raise DataValidationError(f"題目 {question_id} 必須有 4 個選項。")
        for option in options:
            option_id = option.get("id")
            if not option_id or option_id in option_ids:
                raise DataValidationError("每個選項都必須有不重複的 id。")
            option_ids.add(option_id)
            _validate_feature_scores(option.get("scores"), f"選項 {option_id}")
    return data


def load_characters() -> dict[str, Any]:
    data = load_json("characters.json")
    characters = data.get("characters")
    if not isinstance(characters, list) or len(characters) != 6:
        raise DataValidationError("characters.json 必須包含 6 位人物。")
    ids = [character.get("id") for character in characters]
    if any(not item for item in ids) or len(ids) != len(set(ids)):
        raise DataValidationError("每位人物都必須有不重複的 id。")
    for character in characters:
        _validate_feature_scores(character.get("features"), f"人物 {character.get('name', '未知')}")
    return data


def load_story() -> dict[str, Any]:
    data = load_json("story.json")
    scenes = data.get("scenes")
    if not isinstance(scenes, list) or len(scenes) != 7:
        raise DataValidationError("story.json 必須包含 7 個場景。")
    valid_states = set(data.get("initial_states", {}))
    if len(valid_states) != 5:
        raise DataValidationError("故事必須定義 5 個初始狀態。")
    for scene in scenes:
        options = scene.get("options")
        if not isinstance(options, list) or len(options) != 3:
            raise DataValidationError(f"場景 {scene.get('id')} 必須有 3 個選項。")
        for option in options:
            effects = option.get("effects", {})
            if not effects or not set(effects).issubset(valid_states):
                raise DataValidationError(f"故事選項 {option.get('id')} 的狀態變化無效。")
            for conditional in option.get("conditional_effects", []):
                conditional_states = set(conditional.get("effects", {}))
                if not conditional_states.issubset(valid_states):
                    raise DataValidationError(f"故事選項 {option.get('id')} 的條件狀態變化無效。")
    special_rules = data.get("special_endings", {}).get("rules", [])
    for rule in special_rules:
        if rule.get("state") not in valid_states or rule.get("direction") not in {"low", "high"}:
            raise DataValidationError("特殊結局規則包含無效的狀態或方向。")
        if not isinstance(rule.get("threshold"), (int, float)):
            raise DataValidationError("特殊結局規則必須包含數值門檻。")
    required_endings = {
        "守護情感型",
        "現實協調型",
        "自我覺醒型",
        "身心耗竭型",
        *(rule["ending"] for rule in special_rules),
    }
    if not required_endings.issubset(set(data.get("endings", {}))):
        raise DataValidationError("故事結局資料不完整。")
    return data


def load_story_presentation() -> dict[str, Any]:
    """載入共用場景的視覺與人物層級資料。"""
    data = load_json("story_presentation.json")
    scenes = data.get("scenes")
    if not isinstance(scenes, dict) or len(scenes) != 7:
        raise DataValidationError("story_presentation.json 必須包含 7 個場景。")
    for scene_id, presentation in scenes.items():
        if not isinstance(presentation, dict) or not presentation.get("background_image"):
            raise DataValidationError(f"場景 {scene_id} 缺少背景圖片設定。")
        required_display_fields = {
            "scene_type",
            "location",
            "time",
            "atmosphere",
            "character_state",
        }
        if not all(presentation.get(field) for field in required_display_fields):
            raise DataValidationError(f"場景 {scene_id} 的敘事呈現設定不完整。")
        if presentation["scene_type"] not in {"opening", "dialogue", "conflict", "decision"}:
            raise DataValidationError(f"場景 {scene_id} 的 scene_type 無效。")
        if not isinstance(presentation.get("fixed_support"), list):
            raise DataValidationError(f"場景 {scene_id} 的固定配角必須是清單。")
        if not isinstance(presentation.get("background_people"), list):
            raise DataValidationError(f"場景 {scene_id} 的背景人物必須是清單。")
    return data


def load_character_story_profiles() -> dict[str, Any]:
    """載入六位人物共用故事的角色化差異資料。"""
    data = load_json("character_story_profiles.json")
    profiles = data.get("characters")
    if not isinstance(profiles, dict) or len(profiles) != 6:
        raise DataValidationError("character_story_profiles.json 必須包含 6 位人物。")
    required_scenes = {f"scene_{index}" for index in range(1, 8)}
    required_reactions = {"emotional", "pragmatic", "awakening", "protective"}
    for character_id, profile in profiles.items():
        if not all(profile.get(key) for key in ("voice", "core_focus", "relationship_frame")):
            raise DataValidationError(f"人物 {character_id} 缺少故事語氣或關注焦點。")
        overlays = profile.get("scene_overlays")
        if not isinstance(overlays, dict) or set(overlays) != required_scenes:
            raise DataValidationError(f"人物 {character_id} 必須包含完整七關角色化資料。")
        if not required_reactions.issubset(set(profile.get("reactions", {}))):
            raise DataValidationError(f"人物 {character_id} 的選擇反應資料不完整。")
        if not isinstance(profile.get("final_feedback"), dict):
            raise DataValidationError(f"人物 {character_id} 缺少結局回饋。")
    return data


def load_story_dialogues() -> dict[str, Any]:
    """載入單一場景的固定多輪對話原型。"""
    data = load_json("story_dialogues.json")
    prototype = data.get("prototype")
    if not isinstance(prototype, dict) or not prototype.get("scene_id"):
        raise DataValidationError("story_dialogues.json 缺少 prototype 場景設定。")

    story = load_story()
    story_scene = next(
        (scene for scene in story["scenes"] if scene["id"] == prototype["scene_id"]),
        None,
    )
    if story_scene is None:
        raise DataValidationError("對話原型指定的故事場景不存在。")
    valid_final_options = {option["id"] for option in story_scene["options"]}

    rounds = prototype.get("rounds")
    if not isinstance(rounds, list) or len(rounds) not in {2, 3}:
        raise DataValidationError("對話原型必須包含 2～3 輪。")
    option_ids: set[str] = set()
    for index, round_data in enumerate(rounds):
        if not all(round_data.get(key) for key in ("id", "stage", "context")):
            raise DataValidationError(f"對話第 {index + 1} 輪資料不完整。")
        options = round_data.get("options")
        if not isinstance(options, list) or len(options) != 3:
            raise DataValidationError(f"對話第 {index + 1} 輪必須有 3 個選項。")
        for option in options:
            required = {"id", "stance", "line", "aside", "tension_delta", "atmosphere"}
            if not all(option.get(key) is not None for key in required):
                raise DataValidationError("對話選項資料不完整。")
            if option["id"] in option_ids:
                raise DataValidationError("對話選項 id 不可重複。")
            option_ids.add(option["id"])
    if not all(option.get("final_option_id") for option in rounds[-1]["options"]):
        raise DataValidationError("最後一輪對話必須映射到既有故事選項。")
    mapped_options = {option["final_option_id"] for option in rounds[-1]["options"]}
    if mapped_options != valid_final_options:
        raise DataValidationError("最後一輪對話必須完整映射目前場景的既有選項。")

    characters = prototype.get("characters")
    if not isinstance(characters, dict) or len(characters) != 6:
        raise DataValidationError("對話原型必須包含 6 位人物的差異設定。")
    required_rounds = {round_data["id"] for round_data in rounds}
    for character_id, character in characters.items():
        stages = character.get("stages")
        if not isinstance(stages, dict) or set(stages) != required_rounds:
            raise DataValidationError(f"人物 {character_id} 的對話階段不完整。")
        for stage in stages.values():
            if not all(stage.get(key) for key in ("emotion", "action", "prompt")):
                raise DataValidationError(f"人物 {character_id} 的對話內容不完整。")
    return data


def load_all_data() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """一次載入並驗證三份資料。"""
    return load_questions(), load_characters(), load_story()


"""固定分支互動故事的狀態與結局引擎。"""

from __future__ import annotations

from copy import deepcopy
from typing import Any


def start_story(
    story_data: dict[str, Any],
    character_name: str,
    character_id: str | None = None,
    dialogue_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """建立獨立故事狀態，避免修改原始 JSON 資料。"""
    from .story_dialogue import initial_dialogue_state

    return {
        "character_name": character_name,
        "character_id": character_id,
        "scene_index": 0,
        "states": deepcopy(story_data["initial_states"]),
        "initial_states": deepcopy(story_data["initial_states"]),
        "choices": [],
        "tag_counts": {"emotional": 0, "pragmatic": 0, "awakening": 0, "protective": 0},
        "flags": [],
        "clues": [],
        "memories": [],
        "finished": False,
        "early_termination": False,
        "ending": None,
        "ending_trigger": None,
        "dialogue_state": initial_dialogue_state(dialogue_data),
    }


def current_scene(story_data: dict[str, Any], session: dict[str, Any]) -> dict[str, Any] | None:
    if session.get("finished"):
        return None
    index = int(session.get("scene_index", 0))
    scenes = story_data["scenes"]
    return scenes[index] if 0 <= index < len(scenes) else None


def condition_matches(condition: dict[str, Any], session: dict[str, Any]) -> bool:
    """判斷旗標與狀態條件；同一 condition 內的條件必須全部成立。"""
    flags = set(session.get("flags", []))
    states = session.get("states", {})
    if not set(condition.get("flags_all", [])).issubset(flags):
        return False
    flags_any = set(condition.get("flags_any", []))
    if flags_any and flags.isdisjoint(flags_any):
        return False
    if any(states.get(key, 0) < value for key, value in condition.get("state_gte", {}).items()):
        return False
    if any(states.get(key, 100) > value for key, value in condition.get("state_lte", {}).items()):
        return False
    return True


def scene_variant_texts(scene: dict[str, Any], session: dict[str, Any]) -> list[str]:
    """回傳由先前選擇觸發的場景因果文字。"""
    return [
        variant["text"]
        for variant in scene.get("variants", [])
        if condition_matches(variant.get("condition", {}), session)
    ]


def find_special_ending(
    story_data: dict[str, Any], session: dict[str, Any]
) -> dict[str, Any] | None:
    """依五項狀態的高低極端值尋找第一個符合的特殊結局。"""
    config = story_data.get("special_endings")
    if not config:
        survival_state = story_data.get("survival_state", "emotional_stability")
        threshold = story_data.get("survival_threshold", 0)
        if session["states"][survival_state] <= threshold:
            return {
                "state": survival_state,
                "direction": "low",
                "threshold": threshold,
                "ending": "身心耗竭型",
            }
        return None

    choice_count = len(session["choices"])
    default_minimum = int(config.get("default_min_choices", 0))
    for rule in config.get("rules", []):
        if choice_count < int(rule.get("min_choices", default_minimum)):
            continue
        value = session["states"][rule["state"]]
        threshold = rule["threshold"]
        matched = value <= threshold if rule["direction"] == "low" else value >= threshold
        if matched:
            return deepcopy(rule)
    return None


def apply_choice(
    story_data: dict[str, Any], session: dict[str, Any], option_id: str
) -> dict[str, Any]:
    """套用目前場景的一個選項，回傳新的 session。"""
    if session.get("finished"):
        raise ValueError("故事已結束，請重新開始。")
    scene = current_scene(story_data, session)
    if scene is None:
        raise ValueError("找不到目前故事場景。")
    option = next((item for item in scene["options"] if item["id"] == option_id), None)
    if option is None:
        raise ValueError("請選擇目前場景中的有效選項。")

    updated = deepcopy(session)
    before = deepcopy(updated["states"])
    combined_effects = deepcopy(option["effects"])
    response_parts = [option["response"]]
    new_flags = list(option.get("sets_flags", []))
    for conditional in option.get("conditional_effects", []):
        if not condition_matches(conditional.get("condition", {}), session):
            continue
        for state_name, delta in conditional.get("effects", {}).items():
            combined_effects[state_name] = combined_effects.get(state_name, 0) + delta
        if conditional.get("response_addon"):
            response_parts.append(f"因果回聲：{conditional['response_addon']}")
        new_flags.extend(conditional.get("sets_flags", []))

    for state_name, delta in combined_effects.items():
        value = updated["states"][state_name] + delta
        updated["states"][state_name] = max(0, min(100, value))
    actual_changes = {
        state_name: updated["states"][state_name] - before[state_name]
        for state_name in updated["states"]
    }
    for tag in option.get("tags", []):
        updated["tag_counts"][tag] = updated["tag_counts"].get(tag, 0) + 1
    updated["flags"] = list(dict.fromkeys([*updated.get("flags", []), *new_flags]))

    updated["choices"].append(
        {
            "scene_id": scene["id"],
            "scene_title": scene["title"],
            "option_id": option["id"],
            "text": option["text"],
            "response": "\n\n".join(response_parts),
            "reason": option["reason"],
            "changes": actual_changes,
            "tags": list(option.get("tags", [])),
        }
    )
    updated["scene_index"] += 1
    special_rule = find_special_ending(story_data, updated)
    if special_rule:
        updated["finished"] = True
        updated["early_termination"] = updated["scene_index"] < len(story_data["scenes"])
        updated["ending"] = special_rule["ending"]
        updated["ending_trigger"] = special_rule
    elif updated["scene_index"] >= len(story_data["scenes"]):
        updated["finished"] = True
        updated["ending"] = determine_ending(updated)
        for name, ending in story_data["endings"].items():
            rule = ending.get("discovery_rule")
            if (rule and condition_matches(rule, updated)
                    and set(rule["clues"]).issubset(updated.get("clues", []))
                    and set(rule["memories"]).issubset(updated.get("memories", []))):
                updated["ending"] = name
                break
    return updated


def determine_ending(session: dict[str, Any]) -> str:
    """依選擇標籤與最終狀態計分；同分時使用固定優先順序。"""
    states = session["states"]
    tags = session["tag_counts"]
    ending_scores = {
        "守護情感型": tags.get("emotional", 0) * 24 + states["trust"] * 0.45 + states["emotional_stability"] * 0.2,
        "現實協調型": tags.get("pragmatic", 0) * 25 + states["family_reputation"] * 0.35 + states["self_protection"] * 0.2,
        "自我覺醒型": tags.get("awakening", 0) * 24 + states["personal_freedom"] * 0.45 + (100 - states["self_protection"]) * 0.1,
    }
    return max(ending_scores, key=ending_scores.get)  # type: ignore[arg-type]


def state_changes(session: dict[str, Any]) -> dict[str, int]:
    return {
        name: session["states"][name] - session["initial_states"][name]
        for name in session["states"]
    }


def story_action_style(session: dict[str, Any]) -> str:
    """將故事內的實際選擇標籤轉成簡短行動風格。"""
    labels = {
        "emotional": "情感守護",
        "pragmatic": "現實協調",
        "awakening": "界線覺醒",
        "protective": "謹慎自保",
    }
    tag = max(session["tag_counts"], key=session["tag_counts"].get)  # type: ignore[arg-type]
    return labels[tag]


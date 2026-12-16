from __future__ import annotations

import pytest

from src.data_loader import load_story
from src.story_engine import (
    apply_choice,
    current_scene,
    scene_variant_texts,
    start_story,
    state_changes,
)


def _play(option_ids: list[str]) -> dict:
    story = load_story()
    session = start_story(story, "測試人物")
    for option_id in option_ids:
        session = apply_choice(story, session, option_id)
    return session


def test_story_choice_changes_state() -> None:
    story = load_story()
    session = start_story(story, "林黛玉")
    updated = apply_choice(story, session, "s1a")
    assert updated["states"] != session["states"]
    assert updated["states"]["trust"] == 52
    assert state_changes(updated)["trust"] == 2
    assert session["states"]["trust"] == 50


def test_story_ends_after_seventh_scene() -> None:
    session = _play(["s1c", "s2c", "s3c", "s4c", "s5a", "s6c", "s7a"])
    assert session["finished"] is True
    assert session["early_termination"] is False
    assert session["scene_index"] == 7
    assert len(session["choices"]) == 7
    assert session["ending"] in {"守護情感型", "現實協調型", "自我覺醒型", "身心耗竭型"}


def test_different_choices_can_produce_all_three_main_endings() -> None:
    emotional = _play(["s1c", "s2c", "s3c", "s4a", "s5b", "s6b", "s7b"])
    pragmatic = _play(["s1c", "s2c", "s3c", "s4c", "s5a", "s6c", "s7a"])
    awakening = _play(["s1c", "s2c", "s3c", "s4c", "s5b", "s6c", "s7b"])
    assert emotional["ending"] == "守護情感型"
    assert pragmatic["ending"] == "現實協調型"
    assert awakening["ending"] == "自我覺醒型"


def test_low_resilience_can_end_story_early_without_self_harm_content() -> None:
    session = _play(["s1c", "s2c", "s3c", "s4c", "s5c"])
    assert session["finished"] is True
    assert session["early_termination"] is True
    assert session["ending"] == "身心耗竭型"
    assert session["scene_index"] == 5
    assert session["states"]["emotional_stability"] <= 15


def test_previous_flags_change_later_scene_and_effects() -> None:
    story = load_story()
    session = apply_choice(story, start_story(story, "薛寶釵"), "s1b")
    scene = current_scene(story, session)
    assert scene is not None
    assert any("友人" in text for text in scene_variant_texts(scene, session))

    updated = apply_choice(story, session, "s2a")
    assert updated["states"]["trust"] == 72
    assert "因果回聲" in updated["choices"][-1]["response"]


def test_story_is_deterministic() -> None:
    path = ["s1c", "s2c", "s3c", "s4c", "s5a", "s6c", "s7a"]
    assert _play(path) == _play(path)


def test_invalid_or_extra_choice_is_rejected() -> None:
    story = load_story()
    session = start_story(story, "史湘雲")
    with pytest.raises(ValueError, match="有效選項"):
        apply_choice(story, session, "not-an-option")

    finished = _play(["s1c", "s2c", "s3c", "s4c", "s5a", "s6c", "s7a"])
    with pytest.raises(ValueError, match="故事已結束"):
        apply_choice(story, finished, "s7a")


def test_all_ten_high_or_low_state_endings_are_reachable() -> None:
    paths = {
        "身心耗竭型": ["s1c", "s2c", "s3c", "s4c", "s5c"],
        "毫無退路型": ["s1a", "s2a", "s3a", "s4a", "s5a", "s6c"],
        "孤立離園型": ["s1c", "s2c", "s3c", "s4b", "s5c"],
        "家門難容型": ["s1c", "s2c", "s3c", "s4a", "s5a", "s6c"],
        "命運代定型": ["s1c", "s2c", "s3b", "s4b", "s5c", "s6a"],
        "定心破局型": ["s1a", "s2b", "s3b", "s4b", "s5b", "s6b"],
        "眾友相扶型": ["s1b", "s2b", "s3b", "s4b"],
        "家門倚重型": ["s1b", "s2b", "s3a", "s4b", "s5c"],
        "自立門戶型": ["s1c", "s2a", "s3b", "s4a", "s5a", "s6c"],
        "持證身退型": ["s1c", "s2c", "s3c", "s4c", "s5b", "s6b"],
    }
    for expected, path in paths.items():
        session = _play(path)
        assert session["ending"] == expected
        assert session["ending_trigger"] is not None
        assert session["finished"] is True

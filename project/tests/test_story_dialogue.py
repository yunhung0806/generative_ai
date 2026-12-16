from __future__ import annotations

from src.data_loader import load_story_dialogues
from src.story_dialogue import (
    apply_dialogue_response,
    continue_dialogue,
    current_character_stage,
    dialogue_choices,
    dialogue_prompt,
    initial_dialogue_state,
)


def _session(character_id: str = "lin_daiyu", character_name: str = "林黛玉") -> dict:
    return {
        "character_id": character_id,
        "character_name": character_name,
        "dialogue_state": initial_dialogue_state(load_story_dialogues()),
    }


def test_dialogue_json_loads_with_three_fixed_rounds() -> None:
    data = load_story_dialogues()
    assert data["prototype"]["scene_id"] == "scene_4"
    assert len(data["prototype"]["rounds"]) == 3
    assert all(len(round_data["options"]) == 3 for round_data in data["prototype"]["rounds"])


def test_dialogue_advances_without_mutating_previous_state() -> None:
    data = load_story_dialogues()
    original = _session()
    answered, option = apply_dialogue_response(data, original, "d4r1_emotional")
    assert original["dialogue_state"]["history"] == []
    assert option["stance"] == "emotional"
    assert answered["dialogue_state"]["awaiting_continue"] is True
    assert "letter_origin" in answered["dialogue_state"]["revealed_info"]

    second = continue_dialogue(data, answered)
    assert second["dialogue_state"]["round_index"] == 1
    assert "對話 2／3" not in dialogue_prompt(data, second)
    assert len(dialogue_choices(data, second)) == 3


def test_three_round_path_is_deterministic_and_maps_to_story_option() -> None:
    data = load_story_dialogues()

    def play() -> tuple[dict, dict]:
        session = _session()
        session, _ = apply_dialogue_response(data, session, "d4r1_pragmatic")
        session = continue_dialogue(data, session)
        session, _ = apply_dialogue_response(data, session, "d4r2_emotional")
        session = continue_dialogue(data, session)
        return apply_dialogue_response(data, session, "d4r3_conditions")

    first, option = play()
    second, second_option = play()
    assert first == second
    assert option == second_option
    assert option["final_option_id"] == "s4b"
    assert first["dialogue_state"]["complete"] is True
    assert len(first["dialogue_state"]["history"]) == 3


def test_character_prompt_emotion_and_action_are_not_name_substitutions() -> None:
    data = load_story_dialogues()
    lin = _session()
    chai = _session("xue_baochai", "薛寶釵")
    assert current_character_stage(data, lin) != current_character_stage(data, chai)
    assert dialogue_prompt(data, lin) != dialogue_prompt(data, chai)

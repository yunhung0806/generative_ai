from __future__ import annotations

from pathlib import Path

import app


def test_full_navigation_callbacks_reach_final_feedback() -> None:
    answers = [
        question["options"][0]["id"]
        for question in app.QUESTIONS_DATA["questions"]
    ]
    index = 0
    stored: list[str | None] = [None] * len(answers)
    for choice in answers[:-1]:
        next_output = app.go_to_next_question(choice, index, stored)
        assert len(next_output) == 9
        index, stored = next_output[0], next_output[1]

    finish_output = app.finish_questionnaire(answers[-1], index, stored)
    rankings = finish_output[4]
    style = finish_output[5]
    session = app.begin_story(rankings[0]["id"])[2]

    story_path = ["s1c", "s2c", "s3c", "dialogue", "s5a", "s6c", "s7a"]
    for option_id in story_path:
        scene = app.current_scene(app.STORY_DATA, session)
        assert scene is not None
        if option_id == "dialogue":
            confirm_output = app.confirm_story_choice("d4r1_protective", session)
            assert len(confirm_output) == 12
            session = app.continue_story_dialogue(confirm_output[0])[0]
            confirm_output = app.confirm_story_choice("d4r2_pragmatic", session)
            session = app.continue_story_dialogue(confirm_output[0])[0]
            confirm_output = app.confirm_story_choice("d4r3_wait", session)
        else:
            if scene["id"] == "scene_5":
                for step in ("ask_delivery", "private"):
                    session = app.continue_story_dialogue(app.confirm_story_choice(step, session)[0])[0]
            if scene["id"] == "scene_6":
                session = app.continue_story_dialogue(app.confirm_story_choice("invite_alone", session)[0])[0]
            if scene["id"] == "scene_7":
                session = app.continue_story_dialogue(app.confirm_story_choice("call_alone", session)[0])[0]
            assert option_id in {option["id"] for option in scene["options"]}
            confirm_output = app.confirm_story_choice(option_id, session)
        assert len(confirm_output) == 12
        session = confirm_output[0]
        advance_output = app.advance_story(session, rankings, style)
        assert len(advance_output) == 21

    assert advance_output[1]["visible"] and not advance_output[-1]["visible"]
    assert session["ending"] in advance_output[2]
    assert "所得" in advance_output[2] and "所失" in advance_output[2]
    assert "相似度" not in advance_output[2] and "若能重來" not in advance_output[2]
    assert Path(advance_output[-3]).name.startswith("scene_7")
    assert advance_output[-2] == app._character_image(rankings[0]["id"])
    ending, reflection, analysis = app.open_reflection(session, rankings, style)
    assert not ending["visible"] and reflection["visible"]
    assert rankings[0]["name"] in analysis and style["name"] in analysis
    assert f"{rankings[0]['similarity']:.1f}%" in analysis
    assert session["choices"][-1]["text"] in analysis
    assert all(q in analysis for q in app.STORY_DATA["endings"][session["ending"]]["reflection_questions"])
    assert app.open_reflection(session, rankings, style)[2] == analysis
    assert len(session["choices"]) == 7


def test_reset_clears_all_user_states() -> None:
    output = app.reset_application()
    assert len(output) == 31
    assert output[7] == 0
    assert output[8] == [None] * 8
    assert output[9] == {}
    assert output[10] == []
    assert output[11] == {}
    assert output[12] is None
    assert output[18] is None
    assert output[19] is None
    assert not output[6]["visible"] and not output[20]["visible"]
    assert output[16] == output[21] == ""
    assert output[22:24] == (None, None)
    assert output[26]["value"] is None and not output[28]["interactive"]
    assert "0／8" in output[30]


def test_special_ending_uses_actual_last_scene_and_trigger():
    session = app.begin_story("lin_daiyu")[2]
    for option_id in ("s1c", "s2c", "s3c", "s4c", "s5c"):
        session = app.apply_choice(app.STORY_DATA, session, option_id)
    result = app.advance_story(session, [], {})
    assert session["early_termination"] and "身心耗竭型" in result[2]
    assert "心力" in result[2] and "林黛玉" in result[2]
    assert Path(result[-3]).name.startswith("scene_5")
    assert result[1]["visible"] and not result[-1]["visible"]


def test_cover_and_character_art_are_available() -> None:
    assert Path(app.COVER_IMAGE).is_file()
    assert set(app.CHARACTER_IMAGES) == {
        character["id"] for character in app.CHARACTERS_DATA["characters"]
    }
    assert all(Path(path).is_file() for path in app.CHARACTER_IMAGES.values())
    detail, image_path = app.update_character_detail("lin_daiyu", {})
    assert "林黛玉" in detail
    assert "五項文本特徵" not in detail
    assert "與你的相似與差異" not in detail
    assert "資料來源與分析限制" not in detail
    assert "需進一步查證" not in detail
    assert Path(image_path).name == "lin_daiyu.png"


def test_character_match_summary_only_shows_the_top_result() -> None:
    rankings = [
        {"name": "王熙鳳", "similarity": 88.8},
        {"name": "薛寶釵", "similarity": 80.0},
    ]
    text = app.format_top_rankings(rankings)
    assert "王熙鳳" in text and "88.8%" in text
    assert "薛寶釵" not in text
    assert "| 排名 |" not in text


def test_story_character_is_locked_to_top_match_not_browser_selection() -> None:
    rankings = [{"id": "jia_tanchun", "name": "賈探春"}]
    intro = app.open_story_intro_for_match(
        rankings, {"name": "現實協調型", "description": "測試"}
    )
    assert "賈探春" in intro[2]
    assert Path(intro[3]).name == "jia_tanchun.png"
    assert "可能面對的衝突" not in intro[2]
    assert "主要相關人物" not in intro[2]
    assert "## 玩法" not in intro[2]
    assert "問卷結果已選定" not in intro[2]

    output = app.begin_story_for_match(rankings)
    session = output[2]
    assert session["character_id"] == "jia_tanchun"
    assert session["character_name"] == "賈探春"
    assert Path(output[7]).name == "jia_tanchun.png"
    assert "第 1 幕" in output[4]
    assert "榮府花廳" in output[4]
    assert "故事旁白" in output[6]
    assert "賈探春" in output[8]
    assert "賈探春對你說" in output[10]
    assert "言外之意" in output[11]
    assert output[13]["choices"][0][0].startswith("「")


def test_story_choice_feedback_uses_natural_language_not_raw_deltas() -> None:
    session = app.begin_story("lin_daiyu")[2]
    output = app.confirm_story_choice("s1b", session)
    text = output[6]["value"]
    assert "關係與處境的變化" in text
    assert "與林黛玉的信任程度" in text
    assert "提升了" in text
    assert "+" not in text
    assert "心力值" not in text
    assert "自保能力" not in text


def test_scene_four_runs_three_dialogue_rounds_before_advancing() -> None:
    session = app.begin_story("lin_daiyu")[2]
    for option_id in ("s1b", "s2b", "s3b"):
        session = app.confirm_story_choice(option_id, session)[0]
    assert session["scene_index"] == 3

    first = app.advance_story(session, [], {})
    assert "對話 1／3" in first[9]["value"]
    assert "未送出" in first[10]

    first_reply = app.confirm_story_choice("d4r1_emotional", session)
    assert first_reply[0]["scene_index"] == 3
    assert first_reply[0]["states"] == session["states"]
    assert "你的回應" in first_reply[6]["value"]
    assert "林黛玉" in first_reply[6]["value"]
    assert first_reply[10]["visible"] is True

    second_turn = app.continue_story_dialogue(first_reply[0])
    assert "對話 2／3" in second_turn[3]["value"]
    second_reply = app.confirm_story_choice("d4r2_pragmatic", second_turn[0])
    third_turn = app.continue_story_dialogue(second_reply[0])
    assert "對話 3／3" in third_turn[3]["value"]

    final_reply = app.confirm_story_choice("d4r3_refuse", third_turn[0])
    assert final_reply[0]["scene_index"] == 4
    assert final_reply[0]["choices"][-1]["option_id"] == "s4a"
    assert final_reply[0]["dialogue_state"]["complete"] is True
    assert "關係與處境的變化" in final_reply[6]["value"]


def test_dialogue_reaction_differs_by_matched_character() -> None:
    def reach_scene_four(character_id: str) -> dict:
        current = app.begin_story(character_id)[2]
        for option_id in ("s1b", "s2b", "s3b"):
            current = app.confirm_story_choice(option_id, current)[0]
        return current

    lin = app.confirm_story_choice("d4r1_protective", reach_scene_four("lin_daiyu"))
    tan = app.confirm_story_choice("d4r1_protective", reach_scene_four("jia_tanchun"))
    assert lin[6]["value"] != tan[6]["value"]
    assert "沉默" in lin[6]["value"]
    assert "決定" in tan[6]["value"]


def test_story_scene_transition_is_registered_in_gradio_config() -> None:
    config = app.build_app().get_config_file()
    element_ids = {
        component["props"].get("elem_id") for component in config["components"]
    }
    javascript = "\n".join(
        dependency["js"]
        for dependency in config["dependencies"]
        if dependency.get("js")
    )

    assert {"story-scene", "final-scene", "reflection-analysis"} <= element_ids
    assert "scene-transition-out" in javascript
    assert "scrollIntoView" in javascript
    assert "prefers-reduced-motion" in javascript

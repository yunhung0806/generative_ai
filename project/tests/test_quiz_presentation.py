import pytest
import app


def test_quiz_renders_choices_without_illustration():
    config = app.build_app().get_config_file()
    ids = {c["props"].get("elem_id") for c in config["components"]}
    assert "quiz-image" not in ids and "quiz-choice" in ids


def test_page_marks_follow_backward_navigation():
    answers = [None] * app.QUESTION_COUNT
    second = app.go_to_next_question("q1a", 0, answers)
    assert "第 2／8 題" in second[2]
    assert second[2].count('class="past"') == second[2].count('class="current"') == 1
    first = app.go_to_previous_question(None, 1, second[1])
    assert "第 1／8 題" in first[2] and 'class="past"' not in first[2]
    assert first[4]["value"] == "q1a"


def test_ink_tracks_small_reply_changes_and_is_static_on_scene_entry():
    entry = app.begin_story("lin_daiyu")
    assert "ink-changed" not in entry[14]
    run = app.inline_reply("seat_qinghe", entry[2])[0]
    result = app.inline_reply("s1a", run)
    html = result[7]
    for key in app.PORTRAIT_STATES:
        before, after = run["states"][key], result[0]["states"][key]
        assert f"--fill:{after}%;--before:{before}%" in html
    assert html.count('aria-label="上升"') == 2 and html.count('aria-label="下降"') == 1
    assert "ink-changed" not in app.advance_story(result[0], [], {})[15]


def test_story_waits_for_choice_on_entry_and_in_dialogue():
    entry = app.begin_story("lin_daiyu")
    assert "scene_1_banquet.png" in entry[5] and entry[13]["value"] is None
    session = entry[2]
    for step in [None, "s1c", "s2c", "s3c"]:
        if step:
            session = app.confirm_story_choice(step, session)[0]
        skipped = app.confirm_story_choice(None, session)
        assert all(v == app.gr.skip() for i, v in enumerate(skipped) if i != 5)
        assert "請先選擇" in skipped[5]["label"]
    replied = app.confirm_story_choice("d4r1_protective", session)
    assert not app.continue_story_dialogue(replied[0])[-2]["interactive"]


def test_blank_navigation_preserves_components_and_reports_all_missing():
    skipped = app.go_to_next_question(None, 0, [None] * 8)
    assert "請先選擇" in skipped[8]
    assert all(v == app.gr.skip() for i, v in enumerate(skipped) if i != 8)
    answers = [q["options"][0]["id"] for q in app.QUESTIONS_DATA["questions"]]
    answers[1], answers[4] = None, "q2a"
    result = app.finish_questionnaire(answers[-1], 7, answers)
    assert all(v == app.gr.skip() for v in result[:-1])
    assert "第 2 題、第 5 題" in result[-1]
    with pytest.raises(app.gr.Error, match="第 2 題、第 5 題"):
        app.view_matches(answers, [])


def test_revising_answer_restores_selection_and_replaces_score():
    stored = [q["options"][0]["id"] for q in app.QUESTIONS_DATA["questions"]]
    prev = app.go_to_previous_question(stored[1], 1, stored)
    assert prev[4]["value"] == stored[0] and prev[6]["interactive"]
    updated = app.go_to_next_question("q1d", 0, prev[1])[1]
    expected = app.evaluate_answers(app.QUESTIONS_DATA, app.CHARACTERS_DATA, ["q1d", *stored[1:]])
    actual = app.finish_questionnaire(updated[-1], 7, updated)
    assert actual[3] == expected["scores"] and actual[4] == expected["rankings"]
    assert app.view_matches(updated, actual[4])[1]["visible"]

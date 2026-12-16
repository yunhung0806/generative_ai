import pytest

import app
from src.story_dialogue import apply_dialogue_response, dialogue_choices


def in_study(character="lin_daiyu"):
    run = app.begin_story(character)[2]
    for choice in ("s1a", "s2a", "s3a"):
        run = app.confirm_story_choice(choice, run)[0]
    return run


def respond(run, choice):
    reply = app.confirm_story_choice(choice, run)[0]
    return app.continue_story_dialogue(reply)[0]


def test_personal_cards_and_missed_evidence():
    data = app.STORY_DIALOGUE_DATA
    lines, outcomes = set(), set()
    for person in data["personal_actions"]:
        run = respond(in_study(person), "d4r1_protective")
        assert run["clues"] == [] and run["memories"] == ["withheld"]
        common_a, common_b, personal = dialogue_choices(data, run)
        assert [common_a[1], common_b[1]] == ["d4r2_emotional", "d4r2_pragmatic"]
        lines.add(personal[0])
        with pytest.raises(ValueError):
            apply_dialogue_response(data, run, "personal_unknown")
        next_run = respond(run, personal[1])
        outcomes.add((next_run["clues"][0], next_run["states"]["trust"] - run["states"]["trust"]))
        with pytest.raises(ValueError):
            apply_dialogue_response(data, next_run, "d4r3_witness")
    assert len(lines) == 6 and len(outcomes) >= 3


def play_letter_path(final):
    run = respond(in_study(), "d4r1_emotional")
    run = respond(run, "d4r2_pragmatic")
    assert run["clues"] == ["letter_origin", "rumor_link"]
    assert "d4r3_witness" in dict(dialogue_choices(app.STORY_DIALOGUE_DATA, run)).values()
    run = app.confirm_story_choice(final, run)[0]
    echo = app.advance_story(run, [], {})[10]
    assert app.STORY_DIALOGUE_DATA["memories"][run["memories"][-1]] in echo
    run = respond(run, "ask_hand")
    run = respond(run, "companion" if final == "d4r3_witness" else "scribe")
    for choice in ("s5a", "s6a", "s7a"):
        if choice == "s6a":
            run = respond(run, "invite_alone")
        if choice == "s7a":
            run = respond(run, "call_alone")
        run = app.confirm_story_choice(choice, run)[0]
    return run


def test_witness_memory_changes_ending_and_replay_only_keeps_album():
    truth = play_letter_path("d4r3_witness")
    ordinary = play_letter_path("d4r3_refuse")
    assert truth == play_letter_path("d4r3_witness")
    assert truth["ending"] == "真相覺醒型" and ordinary["ending"] != truth["ending"]
    first = app.advance_with_album(ordinary, [], {}, [])
    assert truth["ending"] not in first[-1] and "album-lock" in first[-1]
    assert first[-1].count("尚未啟封") == len(app.STORY_DATA["endings"]) - 1
    second = app.advance_with_album(truth, [], {}, first[-2])
    assert len(second[-2]) == 2 and truth["ending"] in second[-1]
    assert second[-2] == app.advance_with_album(truth, [], {}, second[-2])[-2]
    assert app.reset_application()[12] is None
    fresh = app.begin_story("shi_xiangyun")[2]
    assert all(fresh[k] == [] for k in ("clues", "memories", "flags", "choices"))
    assert fresh["ending"] is None and fresh["states"] == fresh["initial_states"]


def test_hearing_clues_and_promises_gate_questions_and_witnesses():
    from src import hearing
    data = app.STORY_DIALOGUE_DATA["hearing"]
    run = in_study()
    def ids(session):
        return {row["id"] for row in hearing.options(data, session)}
    assert ids(run) == {"ask_delivery"}
    with pytest.raises(ValueError):
        hearing.respond(data, run, "ask_hand")
    for clue, question, witness in (("verifiable_terms","ask_date","keeper"),
                                    ("rumor_link","ask_hand","scribe"), ("letter_origin","ask_seal","gate")):
        entered = {**run, "clues":[clue]}
        assert ids(entered) == {"ask_delivery", question}
        asked, _ = hearing.respond(data, entered, question)
        assert ids(asked) == {"private", witness}
        for memory, person, threshold in [("kept_secret","porter",45), ("witnessed","companion",40)]:
            willing = {**asked, "memories":[memory], "states":{**asked["states"],"trust":threshold}}
            assert person in ids(willing)
            assert person not in ids({**willing, "states":{"trust":threshold - 1}})

import pytest

import app


def choices(state):
    return {key for _, key in app._story_scene_parts(state)[-1]["choices"]}


def play(state, *moves):
    for move in moves:
        assert move in choices(state)
        state = app.inline_reply(move, state)[0]
    return state


@pytest.mark.parametrize("seat,poet,inquiries,contact,clue,reveal", [
    ("seat_qinghe", "poem_scribe", {"rumor_tea", "rumor_ink"}, "rumor_tea", "tea_imprint", "letter_origin"),
    ("seat_xiaoman", "poem_lanyin", {"rumor_post", "rumor_verse"}, "rumor_post", "double_seal", "letter_origin"),
    ("seat_quiet", "poem_scribe", {"rumor_ink"}, "rumor_ink", "ink_sample", "rumor_link"),
    ("seat_quiet", "poem_lanyin", {"rumor_verse"}, "rumor_verse", "uncut_verse", "verifiable_terms"),
])
def test_rumor_contacts_open_one_letter_comparison(seat, poet, inquiries, contact, clue, reveal):
    run = play(app.begin_story("lin_daiyu")[2], seat, "s1a", poet, "s2c")
    assert choices(run) == inquiries | {"rumor_listen"}
    for row in app.STORY_DIALOGUE_DATA["early"]["scene_3"]["options"]:
        if "speaker" in row:
            assert (row["warning"] in app._story_scene_parts(run)[6]) == (row["id"] in inquiries)
    run = play(run, contact)
    assert run["clues"] == [clue] and run["scene_index"] == 2
    assert contact not in choices(run)
    run = play(run, "s3a")
    assert {key for key in choices(run) if key.startswith("check_")} == {"check_" + clue}
    run = play(run, "check_" + clue)
    assert reveal in run["clues"]
    assert app.STORY_DIALOGUE_DATA["letter_checks"][clue][1] in run["conversation"]["turns"][0]


def test_solitary_route_and_fresh_run():
    fresh = app.begin_story("xue_baochai")[2]
    run = play(fresh, "seat_quiet", "s1a", "poem_quiet", "s2c")
    assert choices(run) == {"rumor_listen"}
    assert "value" not in app.inline_reply("rumor_tea", run)[6]
    run = play(run, "rumor_listen", "s3a")
    assert not run["clues"] and not any(k.startswith("check_") for k in choices(run))
    assert fresh == app.begin_story("xue_baochai")[2]

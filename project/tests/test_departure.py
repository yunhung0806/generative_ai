import pytest

import app
from src import departure


def test_promises_produce_distinct_routes_without_mutating_templates():
    data = app.STORY_DIALOGUE_DATA["departure"]
    scene = app.STORY_DATA["scenes"][-1]
    for speaker in data["terms"]:
        run = {"character_name":"林黛玉","marriage":{"advocate":speaker},"flags":["protected_friend"]}
        run, reply = departure.inquire(data, run, "call_" + speaker)
        assert reply
        routes = departure.route_scene(data, run, scene)["options"]
        assert routes[-1]["id"] == "aid_" + speaker
        assert "deed_" + speaker not in [o["id"] for o in routes]
        run["flags"].append("marriage_term_" + speaker)
        assert departure.route_scene(data, run, scene)["options"][-1]["id"] == "deed_" + speaker
    assert len(scene["options"]) == 3
    alone = {"character_name":"林黛玉","flags":["sacrificed_friend"]}
    with pytest.raises(ValueError):
        departure.inquire(data, alone, "call_qinghe")
    assert departure.contacts(alone) == ["alone"]


def test_inline_full_story_keeps_each_exchange_until_explicit_scene_change():
    run = app.begin_story("lin_daiyu")[2]
    steps = [
        ["seat_qinghe", "s1a"], ["poem_scribe", "s2c"], ["rumor_tea", "s3a"],
        ["d4r1_emotional","d4r2_pragmatic","d4r3_refuse"],
        ["ask_delivery","gate","s5a"],["invite_gate","term_gate"],["call_gate","deed_gate"],
    ]
    for i, choices in enumerate(steps):
        previous = ""
        for n, key in enumerate(choices):
            out = app.inline_reply(key, run)
            run = out[0]
            transcript = out[6]["value"]
            assert previous in transcript and len(transcript) > len(previous)
            assert run["conversation"]["scene"] == f"scene_{i+1}"
            assert out[-1]["visible"] == (n == len(choices)-1)
            previous = transcript
        assert run["scene_index"] == i+1
    assert run["finished"] and "deed_gate" in run["flags"]
    assert run["choices"][-1]["option_id"] == "deed_gate"

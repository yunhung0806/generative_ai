import pytest

import app
from src import marriage


def test_stance_and_testimony_jointly_open_terms():
    data = app.STORY_DIALOGUE_DATA["marriage"]
    for witness in ("gate", "keeper", "scribe", "companion", "porter", "private"):
        for flag, ally in [("protected_friend","qinghe"), ("reformed_rules","clerk"), ("sacrificed_friend",None)]:
            run = {"flags":[flag], "hearing":{"witness":witness}, "character_name":"林黛玉"}
            allowed = marriage.supporters(run)
            assert ("qinghe" in allowed) == (ally == "qinghe")
            assert ("clerk" in allowed) == (ally == "clerk")
            assert (witness in allowed) == (witness != "private" and bool(ally))
            for speaker in allowed:
                updated, reply = marriage.invite(data, run, "invite_" + speaker)
                scene = app.STORY_DATA["scenes"][5]
                offered = {key for _, key in marriage.choices(data, updated, scene)}
                assert offered == {"s6a","s6b","s6c"} | ({"term_" + speaker} if speaker != "alone" else set())
                assert reply and "marriage" not in run


def test_gate_witness_returns_and_condition_is_recorded_in_reflection():
    run = app.begin_story("lin_daiyu")[2]
    for pick in ("s1a","s2a","s3a","s4a"):
        run = app.apply_choice(app.STORY_DATA, run, pick)
    for step in ("ask_delivery","gate"):
        run = app.continue_story_dialogue(app.confirm_story_choice(step, run)[0])[0]
    run = app.confirm_story_choice("s5a",run)[0]
    consent = app.confirm_story_choice("invite_gate",run)[0]
    with pytest.raises(app.gr.Error):
        app.confirm_story_choice("term_gate",consent)
    ready = app.continue_story_dialogue(consent)[0]
    with pytest.raises(app.gr.Error):
        app.confirm_story_choice("term_keeper",ready)
    settled = app.confirm_story_choice("term_gate",ready)[0]
    assert "marriage_term_gate" in settled["flags"]
    assert settled["choices"][-1]["option_id"] == "term_gate"
    if not settled["finished"]:
        settled = app.inline_reply("call_gate", settled)[0]
        settled = app.confirm_story_choice("s7a",settled)[0]
    rank = [{"id":"lin_daiyu","name":"林黛玉","similarity":90,"most_similar":[],"most_different":[]}]
    html = app.open_reflection(settled,rank,{"name":"謹慎觀察型"})[2]
    assert "阿桂署名作證" in html and "阿桂替你開口" in html
    assert "keepsake-portrait" in html and "memory-strip" in html
    assert app.STORY_DIALOGUE_DATA["marriage"]["gate"]["term"] in html


def test_early_reflection_excludes_unplayed_marriage():
    run = app.begin_story("lin_daiyu")[2]
    for pick in ("s1c","s2c","s3c","s4c","s5c"):
        run = app.apply_choice(app.STORY_DATA,run,pick)
    rank = [{"id":"lin_daiyu","name":"林黛玉","similarity":90,"most_similar":[],"most_different":[]}]
    html = app.open_reflection(run,rank,{"name":"謹慎觀察型"})[2]
    assert "家族與好友" in html and "被安排的人生" not in html

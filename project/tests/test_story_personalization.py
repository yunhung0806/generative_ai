from __future__ import annotations

from copy import deepcopy
from pathlib import Path

from src.data_loader import (
    PROJECT_ROOT,
    load_character_story_profiles,
    load_characters,
    load_story,
    load_story_presentation,
)
from src.story_engine import apply_choice, start_story
from src.story_personalization import (
    render_chapter_heading,
    render_character_dialogue,
    render_character_inner_state,
    render_character_meta,
    render_character_reaction,
    render_personalized_scene,
    render_related_characters,
    safe_asset_path,
    state_label,
    story_action_choices,
    story_background_path,
)


def test_six_profiles_share_seven_base_scenes_but_render_differently() -> None:
    story = load_story()
    profiles = load_character_story_profiles()
    original = deepcopy(story)
    lin = start_story(story, "林黛玉", "lin_daiyu")
    chai = start_story(story, "薛寶釵", "xue_baochai")

    lin_text = render_personalized_scene(story, lin, profiles)
    chai_text = render_personalized_scene(story, chai, profiles)
    assert story == original
    assert story["scenes"][0]["id"] == "scene_1"
    assert "林黛玉" in lin_text and "薛寶釵" in chai_text
    assert lin_text != chai_text
    assert "感受" in lin_text
    assert "局勢" in profiles["characters"]["xue_baochai"]["voice"]


def test_every_character_has_identity_image_voice_focus_and_all_overlays() -> None:
    profiles = load_character_story_profiles()["characters"]
    characters = load_characters()["characters"]
    assert set(profiles) == {item["id"] for item in characters}
    for character in characters:
        profile = profiles[character["id"]]
        assert character["identity"]
        assert profile["voice"]
        assert profile["core_focus"]
        assert len(profile["scene_overlays"]) == 7
        image = PROJECT_ROOT / "assets" / "characters" / f"{character['id']}.png"
        assert image.is_file()


def test_same_choice_gets_character_specific_reaction() -> None:
    profiles = load_character_story_profiles()
    lin = render_character_reaction(
        profiles, "lin_daiyu", "林黛玉", ["pragmatic"]
    )
    feng = render_character_reaction(
        profiles, "wang_xifeng", "王熙鳳", ["pragmatic"]
    )
    assert lin != feng
    assert "林黛玉" in lin and "王熙鳳" in feng


def test_character_id_remains_locked_while_story_advances() -> None:
    story = load_story()
    session = start_story(story, "史湘雲", "shi_xiangyun")
    updated = apply_choice(story, session, "s1b")
    assert updated["character_id"] == "shi_xiangyun"
    assert updated["character_name"] == "史湘雲"


def test_presentation_separates_main_support_and_background_people() -> None:
    presentation = load_story_presentation()
    text = render_related_characters(presentation, "scene_5", "賈寶玉")
    assert "主要互動人物：** 賈寶玉" in text
    assert "固定配角：** 好友青禾" in text
    assert "背景人物（文字提及）" in text


def test_scene_presentation_provides_chapter_and_character_layers() -> None:
    story = load_story()
    presentation = load_story_presentation()
    profiles = load_character_story_profiles()
    characters = load_characters()
    session = start_story(story, "薛寶釵", "xue_baochai")

    chapter = render_chapter_heading(story, presentation, session)
    meta = render_character_meta(characters, presentation, story, session)
    dialogue = render_character_dialogue(story, session, profiles)
    inner = render_character_inner_state(story, session, profiles)
    choices = story_action_choices(story["scenes"][0])

    assert "第 1 幕" in chapter
    assert "榮府花廳" in chapter and "暮春午後" in chapter
    assert "薛寶釵" in meta and "此刻" in meta
    assert "薛寶釵對你說" in dialogue
    assert "言外之意" in inner and "可能更在意" in inner
    assert len(choices) == 3
    assert all("——" in label for label, _ in choices)


def test_backgrounds_exist_and_missing_asset_is_safe() -> None:
    presentation = load_story_presentation()
    for scene_id in presentation["scenes"]:
        path = story_background_path(presentation, scene_id, PROJECT_ROOT)
        assert path is not None and Path(path).is_file()
    assert safe_asset_path(PROJECT_ROOT, "assets/story/not-found.png") is None
    fallback = safe_asset_path(
        PROJECT_ROOT,
        "assets/story/not-found.png",
        "assets/cover_group.png",
    )
    assert fallback is not None and Path(fallback).name == "cover_group.png"


def test_trust_label_is_personalized_but_state_field_is_generic() -> None:
    story = load_story()
    assert "trust" in story["initial_states"]
    assert state_label(story, "trust", "薛寶釵") == "與薛寶釵的信任程度"
    assert state_label(story, "personal_freedom", "薛寶釵") == story["state_labels"]["personal_freedom"]

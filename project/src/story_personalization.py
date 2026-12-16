"""將固定故事模板套用不同文本人物的呈現層。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .story_engine import current_scene, scene_variant_texts


SCENE_TYPE_LABELS = {
    "opening": "序幕",
    "dialogue": "私語",
    "conflict": "風波",
    "decision": "抉擇",
}

ACTION_TAG_HINTS = {
    "emotional": "先照顧關係與真實感受",
    "pragmatic": "先處理現實條件與可行結果",
    "awakening": "表明界線，爭取自己的選擇",
    "protective": "降低眼前風險，為自己保留退路",
}


def get_profile(profiles_data: dict[str, Any], character_id: str) -> dict[str, Any]:
    try:
        return profiles_data["characters"][character_id]
    except KeyError as exc:
        raise ValueError(f"找不到人物故事設定：{character_id}") from exc


def safe_asset_path(
    project_root: Path, relative_path: str | None, fallback: str | None = None
) -> str | None:
    """圖片不存在時回傳可用備援；兩者皆無則回傳 None，不讓 UI 崩潰。"""
    for candidate in (relative_path, fallback):
        if not candidate:
            continue
        path = Path(candidate)
        resolved = path if path.is_absolute() else project_root / path
        if resolved.is_file():
            return str(resolved)
    return None


def story_background_path(
    presentation_data: dict[str, Any], scene_id: str, project_root: Path
) -> str | None:
    scene = presentation_data.get("scenes", {}).get(scene_id, {})
    return safe_asset_path(project_root, scene.get("background_image"))


def scene_presentation(
    presentation_data: dict[str, Any], scene_id: str
) -> dict[str, Any]:
    try:
        return presentation_data["scenes"][scene_id]
    except KeyError as exc:
        raise ValueError(f"找不到場景呈現設定：{scene_id}") from exc


def render_chapter_heading(
    story_data: dict[str, Any],
    presentation_data: dict[str, Any],
    session: dict[str, Any],
) -> str:
    scene = current_scene(story_data, session)
    if scene is None:
        raise ValueError("找不到目前故事場景。")
    presentation = scene_presentation(presentation_data, scene["id"])
    title = scene["title"].split("：", 1)[-1]
    type_label = SCENE_TYPE_LABELS[presentation["scene_type"]]
    chapter = session["scene_index"] + 1
    return f"""<div class="chapter-card chapter-{presentation['scene_type']}">
<span class="scene-kind">{type_label}</span>
<p class="chapter-kicker">第 {chapter} 幕 ／ 共 {len(story_data['scenes'])} 幕</p>
<h2>{title}</h2>
<p class="chapter-place">{presentation['location']} · {presentation['time']}</p>
<p class="chapter-atmosphere">{presentation['atmosphere']}</p>
</div>"""


def render_story_narration(
    story_data: dict[str, Any], session: dict[str, Any]
) -> str:
    scene = current_scene(story_data, session)
    if scene is None:
        raise ValueError("找不到目前故事場景。")
    echoes = scene_variant_texts(scene, session)
    echo_text = ""
    if echoes:
        echo_text = "\n\n**先前選擇留下的回聲**\n\n" + "\n".join(
            f"- {text}" for text in echoes
        )
    return f"""### 故事旁白

{scene['text']}{echo_text}
"""


def _find_character(characters_data: dict[str, Any], character_id: str) -> dict[str, Any]:
    for character in characters_data["characters"]:
        if character["id"] == character_id:
            return character
    raise ValueError(f"找不到人物：{character_id}")


def render_character_meta(
    characters_data: dict[str, Any],
    presentation_data: dict[str, Any],
    story_data: dict[str, Any],
    session: dict[str, Any],
    emotion: str | None = None,
) -> str:
    scene = current_scene(story_data, session)
    if scene is None:
        raise ValueError("找不到目前故事場景。")
    character = _find_character(characters_data, session["character_id"])
    presentation = scene_presentation(presentation_data, scene["id"])
    return f"""## {character['name']}

**{character['identity']}**

<span class="character-state">此刻：{emotion or presentation['character_state']}</span>
"""


def render_character_dialogue(
    story_data: dict[str, Any],
    session: dict[str, Any],
    profiles_data: dict[str, Any],
) -> str:
    scene = current_scene(story_data, session)
    if scene is None:
        raise ValueError("找不到目前故事場景。")
    profile = get_profile(profiles_data, session["character_id"])
    overlay = profile["scene_overlays"][scene["id"]]
    expectation = overlay["expectation"].rstrip("。")
    if expectation.startswith("希望你"):
        expectation = "我希望你" + expectation[len("希望你") :]
    return f"""### {session['character_name']}對你說

> 「{expectation}。」

{overlay['opening']}
"""


def render_character_inner_state(
    story_data: dict[str, Any],
    session: dict[str, Any],
    profiles_data: dict[str, Any],
) -> str:
    scene = current_scene(story_data, session)
    if scene is None:
        raise ValueError("找不到目前故事場景。")
    profile = get_profile(profiles_data, session["character_id"])
    overlay = profile["scene_overlays"][scene["id"]]
    return f"""**言外之意**  
從此刻的言行看來，對方可能更在意：{overlay['focus']}
"""


def story_action_choices(scene: dict[str, Any]) -> list[tuple[str, str]]:
    """把固定選項包裝成敘事行動卡片文字，不揭露數值。"""
    choices: list[tuple[str, str]] = []
    for option in scene["options"]:
        hints = [ACTION_TAG_HINTS[tag] for tag in option.get("tags", []) if tag in ACTION_TAG_HINTS]
        hint = "；".join(hints) if hints else "讓局勢往新的方向發展"
        choices.append((f"{option['text']} —— {hint}", option["id"]))
    return choices


def render_state_change_narrative(
    story_data: dict[str, Any], session: dict[str, Any], choice: dict[str, Any]
) -> str:
    """用自然語言描述實際變化，不暴露精確增減值。"""
    lines: list[str] = []
    priority = [
        "trust",
        "family_reputation",
        "personal_freedom",
        "emotional_stability",
        "self_protection",
    ]
    for state_name in priority:
        delta = choice["changes"].get(state_name, 0)
        if delta == 0:
            continue
        label = state_label(story_data, state_name, session["character_name"])
        degree = "明顯" if abs(delta) >= 8 else "稍微"
        direction = "提升" if delta > 0 else "下降"
        lines.append(f"- {label}{degree}{direction}了。")
        if len(lines) == 3:
            break
    return "\n".join(lines) if lines else "- 局勢暫時維持原有的平衡。"


def render_personalized_scene(
    story_data: dict[str, Any],
    session: dict[str, Any],
    profiles_data: dict[str, Any],
) -> str:
    scene = current_scene(story_data, session)
    if scene is None:
        raise ValueError("找不到目前故事場景。")
    profile = get_profile(profiles_data, session["character_id"])
    overlay = profile["scene_overlays"][scene["id"]]
    echoes = scene_variant_texts(scene, session)
    echo_text = ""
    if echoes:
        echo_text = "\n\n### 前面選擇帶來的影響\n\n" + "\n".join(
            f"- {text}" for text in echoes
        )
    return f"""## {scene['title']}

{scene['text']}

### {session['character_name']}的回應

{overlay['opening']}

- **此刻關注：** {overlay['focus']}
- **對你的期待：** {overlay['expectation']}
- **互動方式：** {profile['relationship_frame']}{echo_text}

> 人物對話與反應是依文本形象設計的原創角色化模擬，不是原著或影視台詞。
"""


def render_character_reaction(
    profiles_data: dict[str, Any], character_id: str, character_name: str, tags: list[str]
) -> str:
    profile = get_profile(profiles_data, character_id)
    reaction_key = next((tag for tag in tags if tag in profile["reactions"]), "pragmatic")
    return f"**{character_name}的反應：** {profile['reactions'][reaction_key]}"


def render_related_characters(
    presentation_data: dict[str, Any], scene_id: str, character_name: str
) -> str:
    scene = presentation_data.get("scenes", {}).get(scene_id, {})
    fixed = "、".join(scene.get("fixed_support", [])) or "無"
    background = "、".join(scene.get("background_people", [])) or "無"
    return (
        f"**主要互動人物：** {character_name}  \n"
        f"**固定配角：** {fixed}  \n"
        f"**背景人物（文字提及）：** {background}"
    )


def state_label(story_data: dict[str, Any], state_name: str, character_name: str) -> str:
    if state_name == "trust":
        return f"與{character_name}的信任程度"
    return story_data["state_labels"][state_name]

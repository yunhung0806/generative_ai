"""把分析資料轉成 Gradio 可顯示的 Markdown。"""

from __future__ import annotations

from html import escape
from typing import Any

from .character_matcher import find_character
from .scoring import FEATURES
from .story_engine import scene_variant_texts, state_changes, story_action_style


def render_ending_album(titles, unlocked, current: str) -> str:
    cards = []
    for index, title in enumerate(titles, 1):
        number = f"卷 {index:02}"
        if title in unlocked:
            seal = "本回" if title == current else "已閱"
            face = f'<strong>{escape(title)}</strong><small>{seal}</small>'
            kind = "opened"
        else:
            chain = '<i class="album-link"></i>' * 15
            face = (f'<span class="album-hardware" aria-hidden="true"><b>{chain}</b><b>{chain}</b>'
                    '<i class="album-lock"></i></span><span class="album-caption">尚未啟封</span>')
            kind = "sealed"
        cards.append(f'<li class="folio {kind}"><span class="folio-number">{number}</span>{face}</li>')
    return (f'<section class="ending-album"><p>本回收錄 <strong>{escape(current)}</strong>'
            f'　·　已解鎖 {len(unlocked)}／{len(titles)}</p><ul>{"".join(cards)}</ul></section>')


def qualitative_feature_level(value: float) -> str:
    if value >= 75:
        return "非常明顯"
    if value >= 60:
        return "較為明顯"
    if value >= 40:
        return "中等"
    if value >= 25:
        return "較不明顯"
    return "不明顯"


def format_analysis(scores: dict[str, float], style: str, description: str) -> str:
    score_lines = "\n".join(
        f"- {feature}：**{qualitative_feature_level(scores[feature])}**"
        for feature in FEATURES
    )
    return f"""## 你的情境選擇分析

主要行動風格：**{style}**

{description}

{score_lines}

> 此結果只根據本次八個情境選擇推估，是文學探索工具，不是心理診斷。
"""


def format_rankings(rankings: list[dict[str, Any]]) -> str:
    if not rankings:
        return "尚未產生人物配對。"
    first = rankings[0]
    rows = ["| 排名 | 人物 | 文本特徵相似度 |", "|---:|---|---:|"]
    for index, item in enumerate(rankings, start=1):
        marker = " ⭐" if index <= 3 else ""
        rows.append(f"| {index}{marker} | {item['name']} | {item['similarity']:.1f}% |")
    similar = "、".join(name for name, _ in first["most_similar"])
    different = "、".join(name for name, _ in first["most_different"])
    return f"""## 人物配對排名

你的回答與 **{first['name']}** 在部分文本特徵上較接近（{first['similarity']:.1f}%）。這不表示你「就是」該人物。

前三名已以 ⭐ 標示。

{chr(10).join(rows)}

- 與第一名較相似的特徵：{similar}
- 與第一名差異較大的特徵：{different}

> 相似度來自五項特徵的正規化歐氏距離；人物分數是團隊依文本形象建立的分析模型，不是客觀心理量表。
"""


def format_top_rankings(rankings: list[dict[str, Any]]) -> str:
    """人物探索場景只呈現最高相似人物。"""
    if not rankings:
        return "尚未產生人物配對。"
    first = rankings[0]
    return (
        '<header class="match-heading"><div><p>與你最相近的文本人物</p>'
        f'<h1>{escape(first["name"])}</h1></div>'
        f'<div class="match-seal"><span>特徵相似度</span><strong>{first["similarity"]:.1f}%</strong>'
        '</div></header>'
    )


def format_character_detail(
    characters_data: dict[str, Any],
    character_id: str,
    user_scores: dict[str, float] | None = None,
) -> str:
    character = find_character(characters_data, character_id)
    relationships = "".join(f"<li>{escape(item)}</li>" for item in character["relationships"])
    events = "".join(f"<li>{escape(item)}</li>" for item in character["important_events"])
    return (
        f'<p class="match-identity">{escape(character["identity"])}</p>'
        '<details class="match-notes">'
        f'<summary aria-label="展讀{escape(character["name"])}的人物小傳">展讀人物小傳</summary>'
        f'<p>{escape(character["summary"])}</p>'
        f'<h2>核心價值</h2><p>{escape("、".join(character["core_values"]))}</p>'
        f'<h2>人物關係</h2><ul>{relationships}</ul>'
        f'<h2>時代背景</h2><p>{escape(character["historical_context"])}</p>'
        f'<h2>重要事件</h2><ul>{events}</ul></details>'
    )


def format_story_scene(story_data: dict[str, Any], session: dict[str, Any]) -> str:
    scene = story_data["scenes"][session["scene_index"]]
    echoes = scene_variant_texts(scene, session)
    causal_text = ""
    if echoes:
        causal_text = "\n\n### 前面選擇帶來的影響\n\n" + "\n\n".join(
            f"- {text}" for text in echoes
        )
    return f"""## {scene['title']}

你正以 **{session['character_name']}** 的文本特徵作為觀察參照。這是原創情境，不是原著情節。

{scene['text']}{causal_text}
"""


def format_story_states(story_data: dict[str, Any], session: dict[str, Any]) -> str:
    labels = dict(story_data["state_labels"])
    labels["trust"] = f"與{session['character_name']}的信任程度"
    explanations = story_data.get("state_explanations", {})
    threshold = story_data.get("survival_threshold", 0)
    lines = ["### 目前狀態"]
    for key, value in session["states"].items():
        warning = " ⚠️ 接近臨界" if key == "emotional_stability" and value <= threshold + 10 else ""
        explanation = f" — {explanations[key]}" if key in explanations else ""
        lines.append(f"- **{labels[key]}：{value}/100**{warning}{explanation}")
    lines.append(f"\n> {story_data.get('survival_note', '')}")
    return "\n".join(lines)


def format_story_history(story_data: dict[str, Any], session: dict[str, Any]) -> str:
    if not session["choices"]:
        return "### 選擇紀錄\n\n尚未作出選擇。"
    labels = story_data["state_labels"]
    chunks = ["### 選擇紀錄"]
    for index, choice in enumerate(session["choices"], start=1):
        changed = "、".join(
            f"{labels[key]} {value:+d}" for key, value in choice["changes"].items() if value != 0
        )
        chunks.append(
            f"**{index}. {choice['scene_title']}**  \n{choice['text']}  \n"
            f"結果：{choice['response']}  \n狀態：{changed}"
        )
    return "\n\n".join(chunks)


def format_story_result(story_data: dict[str, Any], session: dict[str, Any]) -> str:
    ending_name = session["ending"]
    ending = story_data["endings"][ending_name]
    labels = story_data["state_labels"]
    changes = state_changes(session)
    change_lines = "\n".join(
        f"- {labels[key]}：{session['initial_states'][key]} → {session['states'][key]}（{delta:+d}）"
        for key, delta in changes.items()
    )
    choice_causes = "\n".join(
        f"{index}. **{choice['text']}**：{choice['reason']}"
        for index, choice in enumerate(session["choices"], start=1)
    )
    questions = "\n".join(f"- {question}" for question in ending["reflection_questions"])

    progress = f"完成 {len(session['choices'])}/{len(story_data['scenes'])} 關"
    early_note = "\n\n> 本次因心力到達臨界值而提前結束；這是故事資源機制，不代表心理診斷或真實風險預測。" if session.get("early_termination") else ""

    return f"""# 故事結局：{ending_name}

**進度：{progress}**

{ending['summary']}{early_note}

**故事中的主要行動風格：** {story_action_style(session)}

## 各項狀態與人際變化

{change_lines}

其中「人脈值」代表府內外願意支持你的關係網；「心力值」只是敘事資源。

## 結局形成原因

{choice_causes}

## 得到與失去

- **你得到什麼：** {ending['gained']}
- **你失去什麼：** {ending['lost']}

## 其他可能性

{ending['other_possibilities']}

## 自我反思

{questions}

> 故事結果由固定狀態與規則生成，目的在促進自我反思，不是心理診斷或人生預測。
"""


def _relationship_line(session: dict[str, Any]) -> str:
    delta = state_changes(session)["trust"]
    name = session["character_name"]
    if delta > 0:
        return f"走到這一步，你與{name}比初見時多了一分信任。"
    if delta < 0:
        return f"回想初見，你與{name}之間如今多了一層顧慮。"
    return f"幾番來往，你與{name}仍守著初見時的分寸。"


def format_story_ending(story_data: dict[str, Any], session: dict[str, Any], profile: dict[str, Any]) -> str:
    ending = story_data["endings"][session["ending"]]
    last = session["choices"][-1]
    trigger = session.get("ending_trigger")
    if trigger:
        label = story_data["state_labels"][trigger["state"]]
        direction = "累積到頂點" if trigger["direction"] == "high" else "降至低谷"
        turning_point = f"一路走來，{label}已{direction}，成了這次去留的轉折。"
    elif ending.get("turning_point"):
        turning_point = ending["turning_point"]
    else:
        turning_point = {
            "守護情感型": "幾番有人為難，你選擇照應的那些人，成了變局中可以依靠的牽繫。",
            "現實協調型": "前幾回處理人情與規矩留下的餘地，到此成了安頓眾人的憑藉。",
            "自我覺醒型": "那些由你親自作主、也由你承擔後果的時刻，終於連成了一條去路。",
        }[session["ending"]]
    return f"""# {session['ending']}

{ending['summary']}

在「{last['text']}」這一步之後，故事收筆。{turning_point}{_relationship_line(session)}

**{session['character_name']}臨別時**  
{profile['final_feedback']['closing']}

**所得**　{ending['gained']}

**所失**　{ending['lost']}
"""


def format_final_feedback(story_data, session, rankings, style, portrait_url, scene_images):
    """以人物小箋及本局實際抵達的片段呈現回顧；不顯示未走過的章節。"""
    first = rankings[0]
    name = escape(first["name"])
    ending = story_data["endings"][session["ending"]]
    portrait = f'<img class="keepsake-portrait" src="{escape(portrait_url)}" alt="{name}">' if portrait_url else ""
    moments = session["choices"]
    selected = [item for item in moments if item["scene_id"] in {"scene_5", "scene_6"}]
    if not selected:
        selected.append(moments[0])
    if selected[-1] != moments[-1]:
        selected.append(moments[-1])
    cards = []
    for item in selected:
        scene_id = item["scene_id"]
        url = scene_images.get(scene_id)
        image = f'<img src="{escape(url)}" alt="">' if url else ""
        detail = ""
        if scene_id == "scene_5" and "witness" in session.get("hearing", {}):
            speaker = session.get("hearing", {}).get("speaker")
            detail = f"{speaker}署名作證" if speaker else "證詞留在屋裡"
        elif scene_id == "scene_6" and session.get("marriage"):
            speaker = session.get("marriage", {}).get("speaker", "自己開口")
            detail = "你親自開口" if speaker == "自己開口" else f"{speaker}替你開口"
        cards.append(f'<article>{image}<div><h3>{escape(item["scene_title"].split("：")[-1])}</h3>'
                     f'<p>{escape(item["text"])}</p><small>{escape(detail)}</small></div></article>')
    questions = "".join(f'<li>{escape(q)}</li>' for q in ending["reflection_questions"])
    similar = escape("、".join(k for k, _ in first["most_similar"]))
    different = escape("、".join(k for k, _ in first["most_different"]))
    changes = state_changes(session)
    key = max((k for k in changes if k != "trust"), key=lambda k: abs(changes[k]))
    direction = "上升" if changes[key] > 0 else "下降" if changes[key] < 0 else "持平"
    return f"""<section class="keepsake"><header>{portrait}<div><small>人物對照 · 文本相似度 {first['similarity']:.1f}%</small>
<h2>{name}</h2><p>相近 · {similar}<br>相異 · {different}</p></div></header>
<dl><div><dt>問卷傾向</dt><dd>{escape(style)}</dd></div>
<div><dt>此行作風</dt><dd>{escape(story_action_style(session))}</dd></div></dl>
<h2>回望此行</h2><div class="memory-strip">{''.join(cards)}</div>
<p>{escape(_relationship_line(session))}</p>
<details><summary>所得與代價 · {escape(session['ending'])}</summary>
<p>{escape(ending['gained'])}<br>{escape(ending['lost'])}</p>
<small>此行的處境變化 · {escape(story_data['state_labels'][key])}{direction}</small></details>
<aside><h3>若能重來</h3><ul>{questions}</ul></aside>
<small>問卷依文本模型比對，故事依本局選擇推演。僅供文學探索。</small></section>"""


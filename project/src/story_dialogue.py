"""固定分支的多輪對話狀態與呈現工具。"""

from __future__ import annotations

from copy import deepcopy
from typing import Any


def _prototype(dialogue_data: dict[str, Any]) -> dict[str, Any]:
    return dialogue_data["prototype"]


def initial_dialogue_state(dialogue_data: dict[str, Any] | None) -> dict[str, Any] | None:
    if not dialogue_data:
        return None
    prototype = _prototype(dialogue_data)
    return {
        "scene_id": prototype["scene_id"],
        "round_index": 0,
        "history": [],
        "revealed_info": [],
        "tension": 1,
        "awaiting_continue": False,
        "complete": False,
    }


def is_dialogue_scene(
    dialogue_data: dict[str, Any], session: dict[str, Any], scene_id: str | None
) -> bool:
    state = session.get("dialogue_state")
    return bool(
        scene_id
        and state
        and not state.get("complete")
        and scene_id == _prototype(dialogue_data)["scene_id"] == state.get("scene_id")
    )


def current_dialogue_round(
    dialogue_data: dict[str, Any], session: dict[str, Any]
) -> dict[str, Any]:
    state = session.get("dialogue_state")
    if not state or state.get("complete"):
        raise ValueError("目前沒有進行中的對話。")
    rounds = _prototype(dialogue_data)["rounds"]
    index = int(state.get("round_index", 0))
    if not 0 <= index < len(rounds):
        raise ValueError("找不到目前的對話輪次。")
    return rounds[index]


def current_character_stage(
    dialogue_data: dict[str, Any], session: dict[str, Any]
) -> dict[str, str]:
    round_data = current_dialogue_round(dialogue_data, session)
    character_id = session.get("character_id")
    try:
        return _prototype(dialogue_data)["characters"][character_id]["stages"][round_data["id"]]
    except KeyError as exc:
        raise ValueError(f"找不到人物 {character_id} 的對話內容。") from exc


def available_responses(data: dict[str, Any], session: dict[str, Any]) -> list[dict[str, Any]]:
    stage = current_dialogue_round(data, session)
    options = list(stage["options"])
    if stage["id"] == "probe":
        for clue in session.get("clues", []):
            if clue in data["letter_checks"]:
                line, discovery, reveal = data["letter_checks"][clue]
                options.append({"id":"check_" + clue, "line":line, "aside":"取出隨身物證",
                                "reveal":reveal, "reveal_text":discovery, "stance":"pragmatic",
                                "tension_delta":0, "atmosphere":"燈芯一亮，你們把兩張紙移到同一片光裡。"})
    if stage["id"] == "disclosure":
        action = data["personal_actions"][session["character_id"]]
        options[-1] = {
            **options[-1], **action, "id": "personal_" + session["character_id"],
            "aside": f"與{session['character_name']}一道查問", "reveal_text": "",
            "memory": action.get("memory"),
        }
    if stage["id"] == "commitment":
        hidden = data["joint_witness"]
        rule = hidden["requires"]
        clues = set(session.get("clues", []))
        if (len(clues) >= rule["min_clues"] and clues.issuperset(rule["clues"])
                and set(session.get("memories", [])).issuperset(rule["memories"])
                and session.get("states", {}).get("trust", 0) >= rule["trust"]):
            options.append(hidden)
    return options


def dialogue_choices(
    dialogue_data: dict[str, Any], session: dict[str, Any]
) -> list[tuple[str, str]]:
    return [
        (f"「{option['line']}」 —— {option['aside']}", option["id"])
        for option in available_responses(dialogue_data, session)
    ]


def apply_dialogue_response(
    dialogue_data: dict[str, Any], session: dict[str, Any], option_id: str
) -> tuple[dict[str, Any], dict[str, Any]]:
    """依玩家當下可見的回應，記下線索、承諾與信任變化。"""
    state = session.get("dialogue_state")
    if not state or state.get("complete"):
        raise ValueError("目前沒有可以回應的對話。")
    if state.get("awaiting_continue"):
        raise ValueError("請先繼續對話，再選擇下一句回應。")
    round_data = current_dialogue_round(dialogue_data, session)
    option = next((item for item in available_responses(dialogue_data, session) if item["id"] == option_id), None)
    if option is None:
        raise ValueError("請選擇目前對話中的有效回應。")

    updated = deepcopy(session)
    for field, token in (("clues", option.get("reveal")), ("memories", option.get("memory"))):
        if token and (field != "clues" or token in dialogue_data["keepsakes"]):
            values = updated.setdefault(field, [])
            if token not in values:
                values.append(token)
    if option.get("trust_delta") and "states" in updated:
        updated["states"]["trust"] = max(0, min(100, updated["states"]["trust"] + option["trust_delta"]))
    dialogue_state = updated["dialogue_state"]
    dialogue_state["history"].append(
        {
            "round_id": round_data["id"],
            "stage": round_data["stage"],
            "option_id": option["id"],
            "line": option["line"],
            "aside": option["aside"],
            "stance": option["stance"],
        }
    )
    if option.get("reveal"):
        dialogue_state["revealed_info"] = list(
            dict.fromkeys([*dialogue_state["revealed_info"], option["reveal"]])
        )
    dialogue_state["tension"] = max(
        0, min(4, dialogue_state["tension"] + int(option["tension_delta"]))
    )
    is_last = dialogue_state["round_index"] == len(_prototype(dialogue_data)["rounds"]) - 1
    dialogue_state["awaiting_continue"] = not is_last
    dialogue_state["complete"] = is_last
    return updated, deepcopy(option)


def continue_dialogue(
    dialogue_data: dict[str, Any], session: dict[str, Any]
) -> dict[str, Any]:
    state = session.get("dialogue_state")
    if not state or not state.get("awaiting_continue") or state.get("complete"):
        raise ValueError("目前沒有等待繼續的對話。")
    updated = deepcopy(session)
    updated["dialogue_state"]["round_index"] += 1
    updated["dialogue_state"]["awaiting_continue"] = False
    current_dialogue_round(dialogue_data, updated)
    return updated


def dialogue_progress(dialogue_data: dict[str, Any], session: dict[str, Any]) -> str:
    state = session["dialogue_state"]
    rounds = _prototype(dialogue_data)["rounds"]
    round_data = current_dialogue_round(dialogue_data, session)
    return (
        '<div class="dialogue-progress">'
        f'<span>對話 {state["round_index"] + 1}／{len(rounds)}</span>'
        f'<strong>目前階段：{round_data["stage"]}</strong>'
        "</div>"
    )


def dialogue_prompt(
    dialogue_data: dict[str, Any], session: dict[str, Any]
) -> str:
    round_data = current_dialogue_round(dialogue_data, session)
    stage = current_character_stage(dialogue_data, session)
    history = session["dialogue_state"]["history"]
    branch = ""
    if history:
        previous_stance = history[-1]["stance"]
        branch = round_data.get("branch_context", {}).get(previous_stance, "")
    branch_text = f"\n\n*{branch}*" if branch else ""
    return f"""### {session['character_name']}對你說

> 「{stage['prompt']}」

{round_data['context']}{branch_text}
"""


def dialogue_inner_state(
    dialogue_data: dict[str, Any], session: dict[str, Any], focus: str
) -> str:
    state = session["dialogue_state"]
    tension_labels = ["彼此願意坦白", "仍在試探", "話語開始緊繃", "立場明顯對峙", "幾乎沒有轉圜"]
    clues = session.get("clues", [])
    clue_text = "手中尚無物證" if not clues else "已記下：" + "、".join(dialogue_data["keepsakes"][c] for c in clues)
    return f"""**言外之意**  
對方此刻更在意：{focus}  
談話氣氛：{tension_labels[state['tension']]}；{clue_text}。
"""


def dialogue_exchange(
    dialogue_data: dict[str, Any],
    session: dict[str, Any],
    option: dict[str, Any],
    character_reaction: str,
) -> str:
    round_data = _prototype(dialogue_data)["rounds"][
        len(session["dialogue_state"]["history"]) - 1
    ]
    stage = _prototype(dialogue_data)["characters"][session["character_id"]]["stages"][
        round_data["id"]
    ]
    reveal = ""
    if option.get("reveal_text"):
        reveal = f"\n\n**談話中浮現的線索**  \n{option['reveal_text']}"
    tension_text = {
        -1: f"{session['character_name']}的防備稍稍鬆開。",
        0: "你們仍保留各自的判斷，談話卻比先前清楚。",
        1: "立場變得更鮮明，屋內的緊張也隨之加深。",
    }[int(option["tension_delta"])]
    return f"""<div class="user-speech">
<span>你的回應</span>
<blockquote>「{option['line']}」</blockquote>
<small>{option['aside']}</small>
</div>

<div class="character-reply">
<strong>{session['character_name']} · {stage['emotion']}</strong>

{stage['action']}

> {character_reaction}
</div>

### 此刻的變化

{option['atmosphere']} {tension_text}{reveal}
"""

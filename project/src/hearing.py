"""青禾案的追問與證詞；陳詞仍交由原故事引擎結算。"""
from copy import deepcopy


def stage(session):
    hearing = session.get("hearing", {})
    if "question" not in hearing:
        return "問藥"
    return "陳詞" if "witness" in hearing else "請證"


def options(data, session):
    phase = stage(session)
    if phase == "陳詞":
        return []
    hearing = session.get("hearing", {})
    rows = data["questions" if phase == "問藥" else "witnesses"]
    return [row for row in rows
            if (not row.get("clue") or row["clue"] in session.get("clues", []))
            and (not row.get("memory") or row["memory"] in session.get("memories", []))
            and (not row.get("asked") or hearing.get("question") in row["asked"])
            and session["states"]["trust"] >= row.get("trust", 0)]


def respond(data, session, choice):
    if session.get("hearing", {}).get("waiting"):
        raise ValueError("請先讀完證詞，再繼續。")
    row = next((r for r in options(data, session) if r["id"] == choice), None)
    if not row:
        raise ValueError("請從眼前可以追問的人與事當中選一項。")
    updated = deepcopy(session)
    hearing = updated.setdefault("hearing", {})
    key = "question" if stage(session) == "問藥" else "witness"
    hearing[key] = choice
    hearing["waiting"] = True
    name = session["character_name"]
    if key == "witness":
        hearing["speaker"] = row["speaker"].format(name=name)
        updated["flags"].append("hearing_" + choice)
    return updated, f"**你的回應**　「{row['line'].format(name=name)}」\n\n{row['reply'].format(name=name)}"


def prompt(session):
    phase = stage(session)
    if phase == "請證":
        return "### 誰願意落名？\n\n青禾把長凳往旁邊挪了一挪。簾外有人站定，也有人退了半步。你想請誰進來？"
    speaker = session["hearing"]["speaker"]
    evidence = f"{speaker}的證詞已記在案上。" if speaker else "署名處仍空著，堂前只有你與青禾。"
    return f"### 輪到你陳詞\n\n{evidence} 長輩將藥簿轉向你：「這一筆，該怎麼記？」"

"""婚議中的出面人與可議條款，承接青禾案已發生的證詞及陳詞。"""
from .story_personalization import story_action_choices


def supporters(session):
    flags = session["flags"]
    witness = session.get("hearing", {}).get("witness", "private")
    keys = ["alone"]
    if "protected_friend" in flags:
        keys.append("qinghe")
    if "reformed_rules" in flags:
        keys.append("clerk")
    if witness != "private" and ("protected_friend" in flags or "reformed_rules" in flags):
        keys.append(witness)
    return keys


def choices(data, session, scene):
    meeting = session.get("marriage")
    if not meeting:
        return [(data[k]["invite"].format(name=session["character_name"]), "invite_" + k)
                for k in supporters(session)]
    options = story_action_choices(scene)
    row = data[meeting["advocate"]]
    if "term" in row:
        options.insert(1, (f"「{row['term']}」", "term_" + meeting["advocate"]))
    return options


def invite(data, session, choice):
    key = choice.removeprefix("invite_")
    if choice != "invite_" + key or key not in supporters(session) or session.get("marriage"):
        raise ValueError("請選擇此刻願意出面的說話人。")
    row = data[key]
    name = session["character_name"]
    meeting = {"advocate":key, "speaker":row["speaker"].format(name=name), "waiting":True}
    return {**session, "marriage":meeting}, row["reply"].format(name=name)


def negotiation_scene(data, session, scene):
    """具體條款沿用協商路線，並在引擎結算結局前加上該條款的效果。"""
    meeting = session.get("marriage", {})
    key = meeting.get("advocate", "alone")
    row = data[key]
    if "term" not in row:
        return scene
    base = next(o for o in scene["options"] if o["id"] == "s6b")
    effects = dict(base["effects"])
    effects[row["effect"]] += 2
    term = {**base, "id":"term_" + key, "text":row["term"], "response":row["result"],
            "effects":effects, "sets_flags":[*base["sets_flags"], "marriage_term_" + key]}
    return {**scene, "options":[*scene["options"], term]}

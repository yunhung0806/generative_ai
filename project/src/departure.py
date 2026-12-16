"""園門散場：問清援手，再依實際取得的承諾擬出去路。"""
from .story_personalization import story_action_choices


def contacts(session):
    keys = ["alone"]
    flags = session["flags"]
    if "protected_friend" in flags:
        keys.append("qinghe")
    if "reformed_rules" in flags:
        keys.append("clerk")
    advocate = session.get("marriage", {}).get("advocate", "alone")
    if advocate not in keys:
        keys.append(advocate)
    return keys


def inquiry_choices(data, session):
    return [(data[key]["ask"].format(name=session["character_name"]), "call_" + key)
            for key in contacts(session)]


def inquire(data, session, option_id):
    key = option_id.removeprefix("call_")
    if option_id != "call_" + key or key not in contacts(session) or session.get("departure"):
        raise ValueError("請從當前願意回話的人中選一句。")
    reply = data[key]["answer"].format(name=session["character_name"])
    return {**session, "departure":{"contact":key, "waiting":True}}, reply


def route_scene(data, session, scene):
    key = session["departure"]["contact"]
    row = data[key]
    name = session["character_name"]
    routes = list(scene["options"])
    flags = session["flags"]
    if "accepted_marriage" in flags:
        routes.append({**routes[2], "id":"shelter", "text":"我願暫住姻親的別院，先安頓自己。",
                       "response":"對方家送來一把別院的匙。屋裡只鋪了一張床；舊友們的住處，得另行安排。",
                       "sets_flags":["sheltered_with_inlaws"], "conditional_effects":[]})
    elif "refused_marriage" in flags:
        routes.append({**routes[1], "id":"apprentice", "text":"照我當日寫下的生計，去城裡投師。",
                       "response":"你循當日打聽的住址，叩開作坊後門。師傅只肯先試用一月，你解下包袱，應了。",
                       "sets_flags":["left_to_apprentice"], "conditional_effects":[]})
    elif "negotiated_marriage" in flags:
        routes.append({**routes[2], "id":"parley", "text":"趁兩家的婚議還能說話，我去當面借一處暫居。",
                       "response":"媒人帶你見了對方管事。這回能將條件說清，只借住十日，往後衣食仍得自己籌算。",
                       "sets_flags":["temporary_lodging"], "conditional_effects":[]})
    if key == "alone" or row.get("base") != "s7b":
        # 此次未約到同行者；仍可選擇獨自離府。
        routes[1] = {**routes[1], "text":"我自己走，先去城外找一處落腳。",
                     "response":"你把住址留給門房，一個人跨過門檻。日後還能通信，眼前的路卻得自己認。",
                     "sets_flags":["left_alone"], "conditional_effects":[]}
    if key != "alone":
        base = next(o for o in scene["options"] if o["id"] == row["base"])
        def add_route(prefix, text, result):
            routes.append({**base, "id":prefix + key, "text":text.format(name=name),
                           "response":result.format(name=name),
                           "conditional_effects":[],
                           "sets_flags":[prefix + key]})
        add_route("aid_", row["route"], row["result"])
        if "marriage_term_" + key in session["flags"]:
            add_route("deed_", *data["terms"][key])
    return {**scene, "options":routes}


def choices(data, session, scene):
    if not session.get("departure"):
        return inquiry_choices(data, session)
    return story_action_choices(route_scene(data, session, scene))

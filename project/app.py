"""紅樓夢互動式人物探索系統的 Gradio 介面。"""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any
from urllib.parse import quote

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import gradio as gr

from src.character_matcher import find_character
from src import hearing, marriage, departure
from src.feedback import render_ending_album
from src.data_loader import (
    PROJECT_ROOT,
    load_all_data,
    load_character_story_profiles,
    load_story_dialogues,
    load_story_presentation,
)
from src.feedback import (
    format_analysis,
    format_character_detail,
    format_final_feedback,
    format_story_ending,
    format_top_rankings,
)
from src.scoring import FEATURES
from src.story_engine import apply_choice, current_scene, start_story
from src.story_dialogue import (
    apply_dialogue_response,
    continue_dialogue,
    current_character_stage,
    dialogue_choices,
    dialogue_exchange,
    dialogue_inner_state,
    dialogue_progress,
    dialogue_prompt,
    is_dialogue_scene,
)
from src.story_personalization import (
    get_profile,
    render_chapter_heading,
    render_character_dialogue,
    render_character_inner_state,
    render_character_meta,
    render_character_reaction,
    render_related_characters,
    render_state_change_narrative,
    render_story_narration,
    safe_asset_path,
    state_label,
    story_action_choices,
    story_background_path,
)
from src.ui_flow import (
    blank_answers,
    evaluate_answers,
    missing_questions,
    require_complete,
    next_question,
    previous_question,
    question_view,
)


QUESTIONS_DATA, CHARACTERS_DATA, STORY_DATA = load_all_data()
STORY_PRESENTATION_DATA = load_story_presentation()
CHARACTER_STORY_PROFILES = load_character_story_profiles()
STORY_DIALOGUE_DATA = load_story_dialogues()
QUESTION_COUNT = len(QUESTIONS_DATA["questions"])
STORY_SCENE_COUNT = len(STORY_DATA["scenes"])
FIRST_CHARACTER_ID = CHARACTERS_DATA["characters"][0]["id"]
ASSET_DIR = PROJECT_ROOT / "assets"
DIALOGUE_READER_JS = (ASSET_DIR / "dialogue_reader.js").read_text(encoding="utf-8")
COVER_IMAGE = str(ASSET_DIR / "cover_group.png")
CHARACTER_IMAGES = {
    "lin_daiyu": str(ASSET_DIR / "characters" / "lin_daiyu.png"),
    "xue_baochai": str(ASSET_DIR / "characters" / "xue_baochai.png"),
    "jia_baoyu": str(ASSET_DIR / "characters" / "jia_baoyu.png"),
    "jia_tanchun": str(ASSET_DIR / "characters" / "jia_tanchun.png"),
    "wang_xifeng": str(ASSET_DIR / "characters" / "wang_xifeng.png"),
    "shi_xiangyun": str(ASSET_DIR / "characters" / "shi_xiangyun.png"),
}

APP_CSS = """
.conversation-paper {padding:clamp(.65rem,2vw,1.1rem); background:#fffbf3; border:1px solid #d8c4a8; border-radius:16px;}
.conversation-paper .dialogue-box,.conversation-paper .outcome {background:transparent; border:0; margin:0; padding:.2rem 0;}
.conversation-paper #story-choice label {width:100%; cursor:pointer;}
.conversation-paper .user-speech {margin-top:.9rem; color:#553d35;}
.conversation-paper #conversation-log {max-height:min(42dvh,25rem); overflow-y:auto; scrollbar-width:thin; overflow-anchor:none;}
.conversation-paper #conversation-log > div {flex-shrink:0;}
.reader-tools {display:flex; align-items:center; justify-content:flex-end; gap:1.2rem; color:#624b42; font-size:.9rem;}
.reader-tools label {cursor:pointer;} .reader-tools input {accent-color:#815553;}
.conversation-paper {overflow-anchor:none;}
.conversation-paper:not(:has(#conversation-log:not(.hide):not(.hidden))) #dialogue-reader-tools {display:none;}
.reader-tools button {padding:.2rem .55rem; border-bottom:1px solid #b99479; cursor:pointer;}
.ending-album ul {list-style:none; padding:0; display:grid; gap:.7rem; grid-template-columns:repeat(auto-fit,minmax(min(100%,8.5rem),1fr));}
.ending-album .folio {position:relative; overflow:hidden; box-sizing:border-box; min-height:7.6rem; margin:0; padding:.65rem .8rem; border:1px solid #a49173; border-left:5px double #94795b; border-radius:2px 6px 6px 2px; display:flex; flex-direction:column; justify-content:space-between; background:#efe7d8; color:#523d35; box-shadow:inset 0 0 0 3px #f7f1e5;}
.folio-number,.album-caption {font-size:.78rem; letter-spacing:.12em;}
.folio.opened strong {font:600 1.15rem 'Microsoft JhengHei',serif;}
.folio.opened small {align-self:flex-end; color:#893e43; border:1px solid; padding:.05rem .25rem;}
.ending-album .sealed {background:repeating-linear-gradient(95deg,#e2d9c9 0 3px,#e6ddcf 4px 7px); color:#645444;}
.album-caption {align-self:center;}
.album-hardware,.album-hardware b,.album-lock {position:absolute; pointer-events:none;}
.album-hardware {inset:0; display:grid; place-items:center;}
.album-hardware b {display:flex; justify-content:center; width:130%; transform:rotate(13deg);}
.album-hardware b+b {transform:rotate(-13deg);}
.album-link {flex:1; height:6px; border:1.5px solid #837056; border-radius:50%; margin-left:-3px; box-shadow:0 1px 1px #b6a78c, inset 0 1px #eee4ce;}
.album-lock {width:1.65rem; height:1.2rem; border:1px solid #736044; border-radius:3px; background:linear-gradient(120deg,#dcc59b,#aa9068); box-shadow:0 2px 3px #7c695f55;}
.album-lock::before {content:'';position:absolute;left:22%;right:22%;height:.62rem;bottom:100%;border:2px solid #796646;border-bottom:0;border-radius:8px 8px 0 0;}
.album-lock::after {content:'';position:absolute;left:45%;top:30%;width:3px;height:7px;border-radius:50% 50% 1px 1px;background:#66523c;}
.gradio-container {max-width:100% !important; padding:0 !important;}
.scene-shell {max-width:1050px; margin:0 auto; padding:1.25rem;}
.home-full {width:100%; max-width:none; margin:0; padding:0; min-height:100vh;}
.hero {text-align:center; padding:2.2rem; border-radius:18px; background:linear-gradient(135deg,#fff8f2,#f8e7e5);}
.home-full .hero {min-height:100vh; padding:0 0 3rem; border-radius:0; justify-content:flex-start;}
.home-full .cover-art {width:100%;}
.home-full .cover-art img {width:100%; max-height:70vh; object-fit:cover; object-position:center; border-radius:0; box-shadow:none;}
.home-full .prose {max-width:900px; margin:0 auto; padding:0 1.5rem;}
#match-scene {width:100%; max-width:960px; box-sizing:border-box; padding:clamp(.75rem,3vw,2.25rem);}
#match-leaf {align-items:center; padding:clamp(1rem,3vw,2.5rem); gap:clamp(1rem,4vw,3.25rem);
  border:1px solid #cfbfa7; border-top:3px solid #835253; border-radius:3px;
  background:linear-gradient(118deg,#ede4d3,#fcf9f0 48%,#faf4e7);
  box-shadow:0 4px 0 -2px #f6efe1,0 5px 0 -2px #c7b49d,0 12px 30px #50311912;}
#match-portrait {background:#eee4d5; padding:4px; border:1px solid #c9b69c; border-radius:48% 48% 3px 3px; overflow:hidden;}
#match-portrait img {display:block; width:100%; height:clamp(18rem,36vw,29rem); object-fit:cover; object-position:50% 23%; border-radius:48% 48% 1px 1px;}
#match-copy {gap:.9rem; color:#4a3930;}
.match-heading {display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:.6rem; border-bottom:1px solid #cdbaa4; padding-bottom:1.1rem;}
.match-heading p {font-size:.84rem; letter-spacing:.12em; color:#725c50; margin:0 0 .45rem;}
.match-heading h1 {margin:0; color:#4d3034; font:600 clamp(2.25rem,5vw,4rem)/1.15 "Songti TC","PMingLiU",serif; letter-spacing:.08em;}
.match-seal {display:grid; gap:.18rem; justify-items:center; color:#80454b; padding:.45rem .6rem; border:3px double #a16c6b; border-radius:4px;}
.match-seal span {font-size:.75rem; letter-spacing:.06em;}
.match-seal strong {font:600 1.5rem/1.1 Georgia,serif; font-variant-numeric:tabular-nums;}
.match-identity {margin:0 0 .9rem; color:#4e4036; font:1.12rem/1.7 "Songti TC","PMingLiU",serif;}
.match-notes {color:#56463d; font-size:.93rem; line-height:1.7;}
.match-notes summary {width:fit-content; cursor:pointer; color:#72424b; text-decoration:underline; text-underline-offset:.22em;}
.match-notes summary:focus-visible {outline:2px solid #8b5a60; outline-offset:4px;}
.match-notes h2 {font-size:1rem; color:#704c42; margin:1rem 0 .25rem;}
.match-notes p {margin:.6rem 0;} .match-notes ul {padding-inline-start:1.25rem; list-style:disc;}
#match-actions {margin-top:.5rem;}
#match-actions button {min-width:6rem; border-radius:4px;}
#match-actions button.primary {background:#78484b; color:#fffaf2;}
@media(max-width:650px) {
  #match-leaf {flex-direction:column; align-items:stretch;}
  #match-leaf > div {min-width:0!important;}
  #match-portrait {align-self:center; width:min(100%,14rem);}
  #match-portrait img {height:clamp(12rem,31svh,17rem);}
}
#quiz-scene {box-sizing:border-box; width:100%; max-width:1080px; gap:0; padding:clamp(.8rem,4vw,3rem);}
.quiz-sheet {gap:0!important; background:#fcf8ef; border:1px solid #d4c4ae; border-top:3px solid #855252;
  box-shadow:0 8px 24px #53362510, 0 3px 0 -1px #f4ecdf, 0 4px 0 -1px #ccbda9; border-radius:3px;}
.quiz-mast {display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:.6rem;
  margin:0 clamp(1rem,3vw,2rem); padding:1rem 0; border-bottom:1px solid #d4c4ae; color:#654743;}
.quiz-mast h1 {margin:0; font:600 1.25rem/1.4 "Songti TC","PMingLiU",serif; letter-spacing:.14em;}
.quiz-page-marker {display:flex; align-items:center; gap:.75rem; font-size:.85rem;}
.quiz-marks {display:flex; gap:4px;}
.quiz-marks i {width:6px; height:13px; background:#ded4c3; border-radius:2px;}
.quiz-marks i.past {background:#bc9990;} .quiz-marks i.current {background:#844849; transform:scaleY(1.22);}
#quiz-spread {align-items:stretch; gap:clamp(1rem,4vw,3.5rem); padding:clamp(1rem,3.4vw,2.5rem);}
.quiz-prompt {padding:.25rem 0; border-top:2px solid #a78768;}
.quiz-prompt h2 {font-family:"Songti TC","PMingLiU",serif; color:#45332f; font-size:clamp(1.4rem,2.5vw,2rem); line-height:1.65;}
#quiz-choice {padding:0; border:0; background:transparent;}
.quiz-foot {margin:0 clamp(1rem,3vw,2rem); padding:.7rem 0 1rem; border-top:1px solid #d4c4ae; align-items:center;}
.quiz-foot p {color:#6b5749; font-size:.88rem;}
#quiz-scene .quiz-foot button {min-width:6rem; flex:0 1 auto; border-radius:4px;}
#quiz-scene .quiz-foot button.primary {background:#78484b; color:#fffaf2;}
@media(max-width:720px) {
  #quiz-spread {flex-direction:column;} #quiz-spread > div {min-width:0!important; width:100%;}
  .quiz-prompt {border-top:0;} .quiz-prompt h2 {margin:0;}
}
#quiz-choice label:has(input[type=radio]) {display:flex; width:100%; cursor:pointer; padding:.75rem 1rem; color:#45352e; background:#faf7f1; border:1px solid #cdc1b2; border-radius:10px;}
#quiz-choice label:has(input[type=radio]:not(:checked)):hover {background:#f2ece2; border-color:#927865;}
#quiz-choice label:has(input:checked) {background:#ecdfd3; border-color:#805760; box-shadow:inset 3px 0 #805760;}
#quiz-choice label:has(input:checked) span {color:#4c3136; font-weight:650;}
#quiz-choice label:has(input:focus-visible) {outline:2px solid #735452; outline-offset:2px;}
#scene-curtain-host {position:absolute; width:0; height:0; overflow:hidden; padding:0; border:0;}
.scene-curtain[open] {position:fixed; inset:0; margin:0; width:100vw; height:100dvh; max-width:none; max-height:none; box-sizing:border-box; padding:clamp(12px, 4vmin, 48px); border:0; background:#fbf8f2; overflow:hidden;}
.scene-curtain::backdrop {background:transparent;}
.scene-curtain img {
  display:block; width:100%; height:100%; object-fit:cover; object-position:center;
  opacity:.92;
  mask-image:radial-gradient(ellipse closest-side at center, #000 56%, rgb(0 0 0 / .90) 72%, rgb(0 0 0 / .42) 90%, transparent 100%);
}
#story-scene.conversation .chapter-heading,
#story-scene.conversation .story-narration {display:none !important;}
#story-scene.conversation .story-character img {max-height:360px;}
#story-scene.reading-reply .dialogue-box, #story-scene.reading-reply .action-heading {display:none;}
.story-shell {max-width:1180px; background:linear-gradient(180deg,#fbf7f0 0%,#f4eee4 100%);}
#story-scene, #final-scene {scroll-margin-top:1rem;}
#story-scene {opacity:1; transform:translateY(0); transition:opacity .28s ease, transform .28s ease;}
#story-scene.scene-transition-out {opacity:0; transform:translateY(10px); pointer-events:none;}
#story-scene.scene-transition-in, #final-scene.scene-transition-in {animation:story-scene-enter .48s cubic-bezier(.22,.8,.32,1) both;}
@keyframes story-scene-enter {
  from {opacity:0; transform:translateY(12px);}
  to {opacity:1; transform:translateY(0);}
}
.story-progress {text-align:center; color:#805b48; font-size:.92rem; letter-spacing:.08em;}
.chapter-card {position:relative; padding:1.35rem 1.6rem 1.15rem; margin-bottom:.8rem; border:1px solid #d8c6ad; border-radius:18px; background:rgba(255,252,246,.94); box-shadow:0 8px 24px rgba(68,40,36,.08);}
.chapter-card h2 {margin:.2rem 0; color:#4d2e2a; font-family:"Microsoft JhengHei",serif; font-size:2rem;}
.chapter-kicker {margin:0; color:#986b59; font-size:.82rem; letter-spacing:.13em;}
.chapter-place {margin:.25rem 0 .65rem; color:#765d50; font-weight:650;}
.chapter-atmosphere {margin:0; color:#5e5148; font-style:italic; line-height:1.8;}
.scene-kind {position:absolute; top:1.1rem; right:1.25rem; padding:.25rem .7rem; border-radius:999px; background:#7d3f48; color:#fff8ef; font-size:.78rem; letter-spacing:.12em;}
.story-narration {padding:1.1rem 1.35rem; margin:.85rem 0 1.1rem; border-left:4px solid #a9875e; border-radius:0 12px 12px 0; background:rgba(255,255,255,.68); line-height:1.9;}
.character-panel {padding:1.1rem 1.25rem; border:1px solid #decfbd; border-radius:16px; background:rgba(255,252,247,.92); box-shadow:0 8px 22px rgba(68,40,36,.07);}
.character-meta h2 {margin-bottom:.25rem; color:#5b3039;}
.character-state {display:inline-block; margin-top:.35rem; padding:.32rem .7rem; border-radius:999px; background:#eee4d6; color:#715748; font-size:.9rem;}
.dialogue-box {position:relative; margin:.8rem 0; padding:1rem 1.2rem; border-radius:16px 16px 16px 4px; background:#fff7ec; border:1px solid #dcc3a1; line-height:1.8;}
.dialogue-box blockquote {border-left:none; margin:.45rem 0; padding:0; color:#4e3431; font-size:1.05rem;}
.dialogue-progress {display:flex; justify-content:space-between; gap:.75rem; margin:.35rem 0 .65rem; padding:.55rem .8rem; border-radius:999px; background:#eadfd3; color:#6b4b42; font-size:.88rem;}
.dialogue-progress strong {color:#58343a;}
.inner-state {padding:.7rem .9rem; border-radius:10px; background:#f1ece6; color:#6a5c54; font-size:.92rem;}
.story-context {color:#76685f; font-size:.9rem;}
.action-heading {margin-top:1.3rem; color:#5a3433;}
.action-cards > .wrap:not([data-testid]) {display:grid !important; grid-template-columns:1fr; gap:.75rem;}
.action-cards > .wrap:not([data-testid]) > label {display:flex !important; width:100% !important; padding:1rem 1.15rem !important; border:1px solid #d8c7b1 !important; border-radius:14px !important; background:#fffdf9 !important; box-shadow:0 4px 14px rgba(68,40,36,.05); transition:.16s ease; line-height:1.55;}
.action-cards > .wrap:not([data-testid]) > label:hover {transform:translateY(-1px); border-color:#9b6267 !important; box-shadow:0 7px 18px rgba(68,40,36,.1);}
.action-cards > .wrap:not([data-testid]) > label:has(input:checked) {background:#f2e4d7 !important; border-color:#935863 !important; box-shadow:0 7px 18px rgba(68,40,36,.12);}
.action-cards > .wrap:not([data-testid]) > label:has(input:checked) span,
.action-cards > .wrap:not([data-testid]) > label input:checked + span {color:#4f2f31 !important; opacity:1 !important; font-weight:700 !important; visibility:visible !important;}
#portrait-states {background:transparent; border:0; padding:0;}
.portrait-states {display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); margin:0;
  padding:.75rem .25rem; border-block:1px solid #c9b89e;
  background:linear-gradient(115deg,#fffaf0,#f3ead9); color:#503c33;}
.portrait-states > div {min-width:0; padding:0 clamp(.4rem,1vw,.85rem); --ink:#884b55;}
.portrait-states > div + div {border-inline-start:1px solid #d9cbb5;}
.portrait-states .family_reputation {--ink:#866139;}
.portrait-states .personal_freedom {--ink:#4d7166;}
.portrait-states dt {margin:0; color:var(--ink); font-size:.8rem; font-weight:600; letter-spacing:.09em;}
.portrait-states dd {margin:.22rem 0 0; line-height:1.4; font-family:"Songti TC","PMingLiU",serif; font-size:1.03rem; font-weight:600;}
.portrait-states .ink-track {display:block; height:3px; margin-top:.45rem; background:#ddd1bf;}
.portrait-states .ink-track::before {content:""; display:block; width:var(--fill); height:100%;
  background:var(--ink); border-radius:0 90% 55% 0;}
.portrait-states .ink-changed .ink-track::before {animation:ink-settle 1.2s ease-in-out both;}
.portrait-states .ink-arrow {display:inline-block; margin-inline-start:.25em; color:var(--ink);
  font:700 .95rem/1 sans-serif; animation:ink-arrow-fade 2.2s both;}
@keyframes ink-settle {from {width:var(--before);} to {width:var(--fill);}}
@keyframes ink-arrow-fade {0% {opacity:0;} 12%,72% {opacity:1;} 100% {opacity:0;}}
@media(prefers-reduced-motion:reduce) {
  .portrait-states .ink-changed .ink-track::before {animation:none;}
  .portrait-states .ink-arrow {animation:ink-arrow-rest 2.2s steps(1,end) both;}
}
@keyframes ink-arrow-rest {from {opacity:1;} to {opacity:0;}}
.outcome {padding:1.1rem 1.25rem; border-radius:14px; background:#fff8e8; border:1px solid #e0c48d; line-height:1.75;}
.user-speech {margin:.25rem 0 1rem 8%; padding:.9rem 1.05rem; border-radius:16px 16px 4px 16px; background:#f1e5d8; border:1px solid #d7bda4;}
.user-speech span {font-size:.8rem; color:#8a5e52; letter-spacing:.08em;}
.user-speech blockquote {margin:.35rem 0; padding:0; border:0; color:#4f3032; font-weight:650;}
.user-speech small {color:#77645c;}
.character-reply {margin:0 8% 1rem 0; padding:1rem 1.1rem; border-radius:16px 16px 16px 4px; background:#fffaf2; border:1px solid #dec6a6; box-shadow:0 5px 16px rgba(68,40,36,.07);}
.character-reply strong {display:block; margin-bottom:.45rem; color:#713f49;}
.character-reply blockquote {margin:.6rem 0 0; padding-left:.8rem; border-left:3px solid #a66e77; color:#4e3431;}
.cover-art img, .character-art img, .story-background img {border-radius:16px; box-shadow:0 10px 30px rgba(68,40,36,.16);}
.character-art img {object-fit:cover; object-position:top center;}
.story-background img {width:100%; max-height:510px; object-fit:cover; object-position:center;}
.story-character img {width:100%; max-height:560px; object-fit:cover; object-position:top center;}
@media (max-width:720px) {.chapter-card h2 {font-size:1.55rem;} .scene-kind {position:static; display:inline-block; margin-bottom:.5rem;} .dialogue-progress {border-radius:12px; flex-direction:column; gap:.15rem;} .user-speech {margin-left:2%;} .character-reply {margin-right:2%;}}
@media (prefers-reduced-motion:reduce) {
  #story-scene {transition:none;}
  #story-scene.scene-transition-in, #final-scene.scene-transition-in {animation:none;}
}
footer {display:none !important;}
#final-scene .story-narration {border-inline-start:3px solid #a78462; padding:1rem 1.4rem;}
#reflection-analysis {max-width:52rem; margin-inline:auto; padding:clamp(1rem,3vw,2.5rem);}
.keepsake {color:#43382e; padding:clamp(14px,3vw,32px); background:#faf5e9; border:1px solid #d9cbb4; border-top:4px solid #835655; border-radius:3px;}
.keepsake header {display:flex; align-items:center; gap:clamp(16px,4vw,36px);}
.keepsake-portrait {width:clamp(80px,20vw,148px); aspect-ratio:4/5; object-fit:cover; object-position:50% 20%; border-radius:70px 70px 3px 3px;}
.keepsake h2,.keepsake h3,.keepsake dd {font-family:'Noto Serif TC','PMingLiU',serif;}
.keepsake header h2 {font-size:clamp(1.8rem,5vw,3rem); margin:.25em 0; letter-spacing:.1em;}
.keepsake p,.keepsake li {line-height:1.65;} .keepsake small,.keepsake dt {color:#6d5c4c;}
.keepsake dl {display:grid;grid-template-columns:1fr 1fr;padding:1rem 0;margin:1.2rem 0;border-block:1px solid #cdbca3;}
.keepsake dl>div+div {border-left:1px solid #cdbca3;padding-left:1rem;} .keepsake dd {margin:.25em 0 0;font-size:1.2rem;}
.memory-strip {display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,11rem),1fr));gap:.75rem;margin:.8rem 0;}
.memory-strip article {background:#fffdf7;border:1px solid #ddcfba;border-radius:3px;overflow:hidden;}
.memory-strip img {width:100%;height:5.5rem;object-fit:cover;} .memory-strip article div {padding:.8rem;}
.memory-strip h3,.memory-strip p {margin:0 0 .35rem;} .keepsake aside {background:#efe6d6;padding:1rem 1.3rem;margin:1rem 0;border-left:3px solid #866660;}
.keepsake aside ul {padding-left:1.2rem;} .keepsake summary {cursor:pointer;padding:.5rem 0;color:#713e43;}
"""

STORY_FADE_OUT_JS = """
async (session, rankings, styleState, album) => {
  const story = document.getElementById("story-scene");
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (story) {
    story.classList.remove("scene-transition-in");
    story.classList.add("scene-transition-out");
  }
  if (!reduceMotion) {
    await new Promise((resolve) => window.setTimeout(resolve, 220));
  }
  return [session, rankings, styleState, album];
}
"""

STORY_ENTER_JS = """
() => {
  window.storyDialogueReader?.stop();
  window.requestAnimationFrame(() => {
    const story = document.getElementById("story-scene");
    const finalScene = document.getElementById("final-scene");
    const finalIsVisible = finalScene && finalScene.offsetParent !== null;
    const reflection = document.getElementById("reflection-analysis");
    const target = reflection && reflection.offsetParent !== null ? reflection : finalIsVisible ? finalScene : story;

    if (story) {
      story.classList.remove("conversation", "reading-reply");
      story.classList.remove("scene-transition-out", "scene-transition-in");
    }
    if (!target) return;

    target.classList.remove("scene-transition-in");
    void target.offsetWidth;
    target.classList.add("scene-transition-in");

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    target.scrollIntoView({
      behavior: reduceMotion ? "auto" : "smooth",
      block: "start"
    });
    window.setTimeout(() => target.classList.remove("scene-transition-in"), 520);
    const curtain = target === story && story.querySelector(".scene-curtain");
    if (!curtain || reduceMotion || curtain.open) return;
    const picture = curtain.querySelector("img");
    if (picture.complete && !picture.naturalWidth) return;
    const play = () => {
      if (!curtain.isConnected || !story.offsetHeight || story.classList.contains("conversation")) return;
      curtain.showModal();
      const animation = curtain.animate([
        {opacity: 0, offset: 0, easing: "ease-out"},
        {opacity: 1, offset: 0.25},
        {opacity: 1, offset: 0.65, easing: "ease-in-out"},
        {opacity: 0, offset: 1}
      ], {duration: 700, fill: "both"});
      const close = () => { if (curtain.open) curtain.close(); };
      animation.onfinish = close;
      curtain.onclick = close;
      curtain.onclose = () => animation.cancel();
    };
    if (picture.complete) play();
    else picture.onload = play;
  });
  return [];
}
"""

plt.rcParams["font.sans-serif"] = [
    "Microsoft JhengHei",
    "Microsoft YaHei",
    "SimHei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False

IMPORTANT_STATES_BY_SCENE = [
    ("family_reputation", "trust", "emotional_stability"),
    ("trust", "family_reputation", "emotional_stability"),
    ("family_reputation", "self_protection", "emotional_stability"),
    ("trust", "self_protection", "emotional_stability"),
    ("trust", "family_reputation", "emotional_stability"),
    ("personal_freedom", "family_reputation", "emotional_stability"),
    ("personal_freedom", "trust", "emotional_stability"),
]


def _character_image(character_id: str) -> str | None:
    return safe_asset_path(PROJECT_ROOT, CHARACTER_IMAGES.get(character_id))


def _top_character_id(rankings: list[dict[str, Any]]) -> str:
    if not rankings:
        raise gr.Error("請先完成問卷與人物配對。")
    return str(rankings[0]["id"])


def _story_visuals(session: dict[str, Any]) -> tuple[str | None, str | None]:
    scene = current_scene(STORY_DATA, session)
    if scene is None:
        return None, _character_image(session["character_id"])
    return (
        story_background_path(STORY_PRESENTATION_DATA, scene["id"], PROJECT_ROOT),
        _character_image(session["character_id"]),
    )


def conversation_scroll_js(reading_reply: bool) -> str:
    return """() => {
      requestAnimationFrame(() => {
        const scene = document.getElementById("story-scene");
        if (!scene) return;
        if (REPLY && scene.querySelector("#story-choice input:checked") === null &&
            scene.querySelector("#story-choice")?.getClientRects().length) return;
        scene.classList.add("conversation");
        scene.classList.toggle("reading-reply", REPLY);
        scene.scrollIntoView({behavior:"instant", block:"start"});
      });
      return [];
    }""".replace("REPLY", "true" if reading_reply else "false")


def create_score_chart(scores: dict[str, float]):
    """建立五項特徵長條圖。"""
    figure, axis = plt.subplots(figsize=(8, 4.2))
    values = [scores[feature] for feature in FEATURES]
    bars = axis.barh(
        FEATURES,
        values,
        color=["#a64b63", "#ad7a2f", "#657153", "#4c7184", "#72558c"],
    )
    axis.set_xlim(0, 100)
    axis.set_xticks([])
    axis.set_xlabel("由左至右代表傾向由弱至強")
    axis.set_title("五項文本特徵的相對分布")
    axis.grid(False)
    figure.tight_layout()
    return figure


def quiz_controls(choice: str | None, index: int, answers: list[str | None]) -> tuple[Any, ...]:
    pending = list(answers)
    pending[index] = choice
    missing = missing_questions(QUESTIONS_DATA, pending)
    selected = index + 1 not in missing
    last = index == QUESTION_COUNT - 1
    hint = "已選擇回應。" if selected else "請先選擇一個回應。"
    if last and missing:
        hint = "請先完成" + "、".join(f"第 {n} 題" for n in missing) + "。"
    if not missing:
        hint = "全部完成，可以查看分析。"
    return (
        gr.update(visible=not last, interactive=selected),
        gr.update(visible=last, interactive=not missing),
        f"已完成 {QUESTION_COUNT - len(missing)}／{QUESTION_COUNT} 題　·　{hint}",
    )


def _quiz_masthead(index: int, progress: str) -> str:
    marks = "".join(
        '<i class="current"></i>' if i == index else '<i class="past"></i>' if i < index else "<i></i>"
        for i in range(QUESTION_COUNT)
    )
    return (f'<header class="quiz-mast"><h1>情境問卷</h1><div class="quiz-page-marker">'
            f'<span>{escape(progress)}</span><span class="quiz-marks" aria-hidden="true">{marks}</span>'
            '</div></header>')


def _question_component_values(index: int, answers: list[str | None]) -> tuple[Any, ...]:
    view = question_view(QUESTIONS_DATA, index, answers)
    return (
        _quiz_masthead(index, view["progress"]),
        f"## {view['text']}",
        gr.update(choices=view["choices"], value=view["value"], interactive=True),
        gr.update(visible=not view["is_first"]),
        *quiz_controls(view["value"], index, answers),
    )


def start_exploration() -> tuple[Any, ...]:
    answers = blank_answers(QUESTION_COUNT)
    question_values = _question_component_values(0, answers)
    return (
        gr.update(visible=False),
        gr.update(visible=True),
        0,
        answers,
        *question_values,
        {},
        [],
        {},
        None,
    )


def go_to_next_question(
    choice: str | None, index: int, answers: list[str | None]
) -> tuple[Any, ...]:
    try:
        new_index, updated = next_question(QUESTIONS_DATA, answers, index, choice)
    except ValueError as exc:
        return (*(gr.skip() for _ in range(8)), str(exc))
    return new_index, updated, *_question_component_values(new_index, updated)


def go_to_previous_question(
    choice: str | None, index: int, answers: list[str | None]
) -> tuple[Any, ...]:
    new_index, updated = previous_question(answers, index, choice)
    return new_index, updated, *_question_component_values(new_index, updated)


def finish_questionnaire(
    choice: str | None, index: int, answers: list[str | None]
) -> tuple[Any, ...]:
    try:
        updated_answers = list(answers)
        updated_answers[index] = choice
        evaluation = evaluate_answers(QUESTIONS_DATA, CHARACTERS_DATA, updated_answers)
    except ValueError as exc:
        return (*(gr.skip() for _ in range(12)), str(exc))

    scores = evaluation["scores"]
    rankings = evaluation["rankings"]
    style_state = {
        "name": evaluation["style"],
        "description": evaluation["style_description"],
    }
    top_character_id = rankings[0]["id"]
    return (
        gr.update(visible=False),
        gr.update(visible=True),
        updated_answers,
        scores,
        rankings,
        style_state,
        format_analysis(scores, style_state["name"], style_state["description"]),
        create_score_chart(scores),
        gr.update(value=top_character_id),
        format_top_rankings(rankings),
        format_character_detail(CHARACTERS_DATA, top_character_id, scores),
        _character_image(top_character_id),
        "全部完成。",
    )


def view_matches(answers: list[str | None], rankings: list[dict[str, Any]]) -> tuple[Any, ...]:
    try:
        require_complete(QUESTIONS_DATA, answers)
    except ValueError as exc:
        raise gr.Error(str(exc)) from exc
    if not rankings:
        raise gr.Error("請先完成問卷分析。")
    return gr.update(visible=False), gr.update(visible=True)


def update_character_detail(
    character_id: str, user_scores: dict[str, float] | None
) -> tuple[str, str | None]:
    return (
        format_character_detail(CHARACTERS_DATA, character_id, user_scores or None),
        _character_image(character_id),
    )


def format_story_intro(character_id: str, style_state: dict[str, str]) -> str:
    character = find_character(CHARACTERS_DATA, character_id)
    profile = get_profile(CHARACTER_STORY_PROFILES, character_id)
    style_name = style_state.get("name", "尚未產生")
    style_description = style_state.get("description", "")
    return f"""# {STORY_DATA['title']}

## 故事背景

暮春的大觀園仍然花木繁盛，賈府內外卻已悄悄浮現裂痕。宴席上的一次冷落，逐漸牽出詩社競逐、府中流言與各方的人情拉攏。

接下來七日，你將與 **{character['name']}** 一同面對這些變化。{character['name']}有自己的判斷與期待，而你的每次回應，都會改變彼此的信任、家族對你的觀感，以及你能保有的生活方向。當昔日繁華真正開始鬆動，你必須決定自己想留下什麼，又願意為什麼離開。

**人物身分：** {character['identity']}

**人物簡介：** {character['summary']}

**說話與互動方式：** {profile['voice']}

**最在意的事：** {profile['core_focus']}

## 你目前的行動風格

**{style_name}**：{style_description}
"""


def open_story_intro(character_id: str, style_state: dict[str, str]) -> tuple[Any, ...]:
    return (
        gr.update(visible=False),
        gr.update(visible=True),
        format_story_intro(character_id, style_state),
    )


def open_story_intro_for_match(
    rankings: list[dict[str, Any]], style_state: dict[str, str]
) -> tuple[Any, ...]:
    character_id = _top_character_id(rankings)
    return (
        gr.update(visible=False),
        gr.update(visible=True),
        format_story_intro(character_id, style_state),
        _character_image(character_id),
    )


def _story_progress(session: dict[str, Any], completed: bool = False) -> str:
    if completed:
        number = len(session["choices"])
        return f"第 {number}／{STORY_SCENE_COUNT} 幕已完成 · 選擇的影響正在展開"
    return f"花影浮沉 · 第 {session['scene_index'] + 1}／{STORY_SCENE_COUNT} 幕"


def _related_characters(session: dict[str, Any]) -> str:
    scene = current_scene(STORY_DATA, session)
    scene_id = scene["id"] if scene else STORY_DATA["scenes"][-1]["id"]
    return render_related_characters(
        STORY_PRESENTATION_DATA, scene_id, session["character_name"]
    )


PORTRAIT_STATES = {
    "trust": ("信任度", ("心存戒備", "尚有保留", "相處平穩", "漸肯交心", "推心置腹")),
    "family_reputation": ("聲望值", ("眾議紛紛", "偶有非議", "家評平穩", "頗受看重", "眾望所歸")),
    "personal_freedom": ("自主值", ("身不由己", "處處受限", "尚有餘地", "多能自主", "去留由己")),
}


def _format_state_subset(
    session: dict[str, Any], scene_index: int, *, important: bool,
    previous_states: dict[str, int] | None = None,
) -> str:
    explanations = STORY_DATA.get("state_explanations", {})
    selected = [
        name for name in session["states"] if (name in PORTRAIT_STATES) == important
    ]
    lines = [] if important else ["### 其他狀態"]
    threshold = STORY_DATA.get("survival_threshold", 0)
    for name in selected:
        value = session["states"][name]
        band = sum(value > upper for upper in (15, 35, 69, 89))
        level = ("危險", "偏低", "穩定", "偏高", "非常突出")[band]
        warning = (
            " ⚠️ 需要留意"
            if name == "emotional_stability" and value <= threshold + 10
            else ""
        )
        label = state_label(STORY_DATA, name, session["character_name"])
        if important:
            short_name, descriptions = PORTRAIT_STATES[name]
            before = previous_states.get(name, value) if previous_states else value
            changed = before != value
            arrow = ""
            if changed:
                direction, symbol = ("上升", "↑") if value > before else ("下降", "↓")
                arrow = f'<span class="ink-arrow" role="img" aria-label="{direction}">{symbol}</span>'
            lines.append(
                f'<div class="{name}{" ink-changed" if changed else ""}" '
                f'style="--fill:{value}%;--before:{before}%" title="{escape(label)}">'
                f'<dt aria-label="{escape(label)}">{short_name}{arrow}</dt><dd>{descriptions[band]}'
                '<span class="ink-track" aria-hidden="true"></span></dd></div>'
            )
        else:
            lines.append(f"- **{label}：{level}**{warning}")
        if not important and name in explanations:
            lines.append(f"  - {explanations[name]}")
    if important:
        return '<dl class="portrait-states" aria-label="目前故事狀態">' + "".join(lines) + "</dl>"
    return "\n".join(lines)


def spoken_choices(choices):
    lines = STORY_DIALOGUE_DATA["spoken_choices"]
    return [(f"「{lines[key]}」" if key in lines and not label.startswith("我自己走") else label, key)
            for label, key in choices]


def early_options(scene_id, session):
    scene = STORY_DIALOGUE_DATA["early"].get(scene_id)
    if not scene or scene_id in session.get("early_rounds", {}):
        return []
    return [row for row in scene["options"]
            if not row.get("needs") or row["needs"] in session["flags"]]


def _story_scene_parts(session: dict[str, Any]) -> tuple[Any, ...]:
    scene = current_scene(STORY_DATA, session)
    if scene is None:
        raise gr.Error("找不到目前故事場景。")
    background, portrait = _story_visuals(session)
    dialogue_active = is_dialogue_scene(STORY_DIALOGUE_DATA, session, scene["id"])
    profile = get_profile(CHARACTER_STORY_PROFILES, session["character_id"])
    if dialogue_active:
        stage = current_character_stage(STORY_DIALOGUE_DATA, session)
        character_meta = render_character_meta(
            CHARACTERS_DATA,
            STORY_PRESENTATION_DATA,
            STORY_DATA,
            session,
            stage["emotion"],
        )
        character_dialogue = dialogue_prompt(STORY_DIALOGUE_DATA, session)
        inner_state = dialogue_inner_state(
            STORY_DIALOGUE_DATA,
            session,
            profile["scene_overlays"][scene["id"]]["focus"],
        )
        choices = dialogue_choices(STORY_DIALOGUE_DATA, session)
        progress = gr.update(
            value=dialogue_progress(STORY_DIALOGUE_DATA, session), visible=True
        )
    else:
        character_meta = render_character_meta(
            CHARACTERS_DATA, STORY_PRESENTATION_DATA, STORY_DATA, session
        )
        character_dialogue = render_character_dialogue(
            STORY_DATA, session, CHARACTER_STORY_PROFILES
        )
        if scene["id"] == "scene_5" and session.get("memories"):
            memory = session["memories"][-1]
            character_dialogue += f"\n\n> 「{STORY_DIALOGUE_DATA['memories'][memory]}」"
            if session["states"]["trust"] >= 50 and session.get("clues"):
                character_dialogue += "\n\n對方把藥簿挪近你，指給你看本該由經手人署名的空格。"
        inner_state = render_character_inner_state(
            STORY_DATA, session, CHARACTER_STORY_PROFILES
        )
        if session.get("clues"):
            evidence = "、".join(STORY_DIALOGUE_DATA["keepsakes"][key] for key in session["clues"])
            inner_state += f"\n\n**隨身線索**　{evidence}"
        choices = story_action_choices(scene)
        progress = gr.update(value="", visible=False)
        openings = early_options(scene["id"], session)
        if openings:
            character_dialogue += "\n\n" + STORY_DIALOGUE_DATA["early"][scene["id"]]["prompt"]
            for row in openings:
                if row.get("warning"):
                    character_dialogue += f"\n\n**{row['speaker']}**　「{row['warning']}」"
            choices = [(f"「{row['line']}」", row["id"]) for row in openings]
            progress = gr.update(value="對話 1／2", visible=True)
        elif scene["id"] == "scene_5":
            choices = _hearing_choices(session, scene)
            progress = gr.update(value="青禾案 · " + hearing.stage(session), visible=True)
        elif scene["id"] == "scene_6":
            data = STORY_DIALOGUE_DATA["marriage"]
            choices = marriage.choices(data, session, scene)
            progress = gr.update(value="婚議 · 誰來開口", visible=True)
            witness = session.get("hearing", {}).get("speaker")
            if "sacrificed_friend" in session["flags"]:
                character_dialogue += "\n\n青禾沒有進來。" + (
                    f"昨日署名的{witness}也沒有替你接話。" if witness else "帷簾垂著，只聽見長輩問你自己的意思。")
            elif "protected_friend" in session["flags"]:
                character_dialogue += "\n\n青禾替你添了茶，卻不走開。昨日你肯聽她說完，今日她也等你開口。"
            else:
                character_dialogue += "\n\n管事捧著新訂的藥庫章程候在門邊，等你示意。"
        elif scene["id"] == "scene_7":
            data = STORY_DIALOGUE_DATA["departure"]
            choices = departure.choices(data, session, scene)
            progress = gr.update(value="園門將閉 · 問去留", visible=True)
            character_dialogue += "\n\n> 「門上要收最後一串鑰匙了。你想先問誰一聲？」"
            offers = [data[k]["offer"].format(name=session["character_name"]) for k in departure.contacts(session) if k != "alone"]
            inner_state = "　·　".join(offers) if offers else "門前的人已散開，眼下要先替自己尋條路。"
    return (
        render_chapter_heading(STORY_DATA, STORY_PRESENTATION_DATA, session),
        (f'<dialog class="scene-curtain" aria-label="{escape(scene["title"])}">'
         f'<img src="./gradio_api/file={quote(Path(background).as_posix(), safe="/:")}" '
         f'alt="{escape(scene["title"])}"></dialog>') if background else "",
        render_story_narration(STORY_DATA, session),
        portrait,
        character_meta,
        progress,
        character_dialogue,
        inner_state,
        _related_characters(session),
        gr.update(
            choices=spoken_choices(choices), value=None, visible=True, interactive=True
        ),
    )


def begin_story(character_id: str) -> tuple[Any, ...]:
    character = find_character(CHARACTERS_DATA, character_id)
    session = start_story(
        STORY_DATA, character["name"], character_id, STORY_DIALOGUE_DATA
    )
    return (
        gr.update(visible=False),
        gr.update(visible=True),
        session,
        _story_progress(session),
        *_story_scene_parts(session),
        _format_state_subset(session, 0, important=True),
        _format_state_subset(session, 0, important=False),
        gr.update(value="", visible=False),
        gr.update(visible=False),
    )


def begin_story_for_match(rankings: list[dict[str, Any]]) -> tuple[Any, ...]:
    return begin_story(_top_character_id(rankings))


def _hearing_choices(session, scene):
    if hearing.stage(session) == "陳詞":
        return story_action_choices(scene)
    return [(row["line"].format(name=session["character_name"]), row["id"])
            for row in hearing.options(STORY_DIALOGUE_DATA["hearing"], session)]


def confirm_story_choice(
    option_id: str | None, session: dict[str, Any] | None
) -> tuple[Any, ...]:
    if not session:
        raise gr.Error("請先從故事入口開始故事。")
    if not option_id:
        return (
            *(gr.skip() for _ in range(5)),
            gr.update(label="請先選擇一個回應，再確認。"),
            *(gr.skip() for _ in range(6)),
        )
    scene = current_scene(STORY_DATA, session)
    dialogue_active = bool(
        scene
        and is_dialogue_scene(STORY_DIALOGUE_DATA, session, scene["id"])
    )
    if dialogue_active:
        return _confirm_dialogue_choice(option_id, session)

    if scene and scene["id"] == "scene_5":
        if session.get("hearing", {}).get("waiting"):
            raise gr.Error("請先繼續對話。")
        if hearing.stage(session) != "陳詞":
            try:
                updated, text = hearing.respond(STORY_DIALOGUE_DATA["hearing"], session, option_id)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return (
                updated, gr.skip(), gr.skip(), gr.skip(), gr.skip(),
                gr.update(visible=False), gr.update(value=text, visible=True),
                gr.skip(), gr.skip(), gr.update(visible=False),
                gr.update(value="繼續對話", visible=True), gr.update(visible=False),
            )

    rules = STORY_DATA
    if scene and scene["id"] == "scene_7":
        data = STORY_DIALOGUE_DATA["departure"]
        if not session.get("departure"):
            try:
                updated, reply = departure.inquire(data, session, option_id)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return (updated, gr.skip(), gr.skip(), gr.skip(), gr.skip(), gr.update(visible=False),
                    gr.update(value=reply, visible=True), gr.skip(), gr.skip(), gr.update(visible=False),
                    gr.update(value="再說一句", visible=True), gr.update(visible=False))
        if session["departure"]["waiting"]:
            raise gr.Error("請先聽完對方的回話。")
        available = departure.route_scene(data, session, scene)
        rules = {**STORY_DATA,"scenes":[available if s["id"] == scene["id"] else s for s in STORY_DATA["scenes"]]}
    if scene and scene["id"] == "scene_6":
        data = STORY_DIALOGUE_DATA["marriage"]
        if not session.get("marriage"):
            try:
                updated, reply = marriage.invite(data, session, option_id)
            except ValueError as exc:
                raise gr.Error(str(exc)) from exc
            return (
                updated, gr.skip(), gr.skip(), gr.skip(), gr.skip(), gr.update(visible=False),
                gr.update(value=f"**{updated['marriage']['speaker']}**　{reply}", visible=True),
                gr.skip(), gr.skip(), gr.update(visible=False), gr.update(value="繼續議親", visible=True),
                gr.update(visible=False),
            )
        if session["marriage"]["waiting"]:
            raise gr.Error("請先聽完席上的回話。")
        negotiated = marriage.negotiation_scene(data, session, scene)
        rules = {**STORY_DATA, "scenes":[negotiated if s["id"] == scene["id"] else s for s in STORY_DATA["scenes"]]}
    try:
        updated = apply_choice(rules, session, option_id)
    except ValueError as exc:
        raise gr.Error(str(exc)) from exc

    latest = updated["choices"][-1]
    completed_scene_index = len(updated["choices"]) - 1
    next_label = "查看故事結局" if updated["finished"] else "進入下一關"
    outcome = f"""### 本次選擇的直接結果

**你的選擇：** {latest['text']}

{latest['response']}

{render_character_reaction(CHARACTER_STORY_PROFILES, updated['character_id'], updated['character_name'], latest['tags'])}

### 關係與處境的變化

{render_state_change_narrative(STORY_DATA, updated, latest)}
"""
    return (
        updated,
        _story_progress(updated, completed=True),
        gr.update(),
        gr.update(),
        gr.update(),
        gr.update(visible=False, interactive=False),
        gr.update(value=outcome, visible=True),
        _format_state_subset(updated, completed_scene_index, important=True, previous_states=session["states"]),
        _format_state_subset(updated, completed_scene_index, important=False),
        gr.update(visible=False, interactive=False),
        gr.update(visible=False),
        gr.update(visible=True, value=next_label),
    )


def _confirm_dialogue_choice(
    option_id: str, session: dict[str, Any]
) -> tuple[Any, ...]:
    stage = current_character_stage(STORY_DIALOGUE_DATA, session)
    profile = get_profile(CHARACTER_STORY_PROFILES, session["character_id"])
    try:
        dialogue_updated, option = apply_dialogue_response(
            STORY_DIALOGUE_DATA, session, option_id
        )
    except ValueError as exc:
        raise gr.Error(str(exc)) from exc

    reaction = render_character_reaction(
        CHARACTER_STORY_PROFILES,
        session["character_id"],
        session["character_name"],
        [option["stance"]],
    ).removeprefix(f"**{session['character_name']}的反應：** ")
    exchange = dialogue_exchange(
        STORY_DIALOGUE_DATA, dialogue_updated, option, reaction
    )
    trust_change = dialogue_updated["states"]["trust"] - session["states"]["trust"]
    if trust_change:
        exchange += "\n\n" + session["character_name"] + ("更願意把話交給你了。" if trust_change > 0 else "收起原件，話裡多了些保留。")
    focus = profile["scene_overlays"]["scene_4"]["focus"]

    if not dialogue_updated["dialogue_state"]["complete"]:
        return (
            dialogue_updated,
            f"花影浮沉 · 第 4／{STORY_SCENE_COUNT} 幕 · 對話仍在進行",
            render_character_meta(
                CHARACTERS_DATA,
                STORY_PRESENTATION_DATA,
                STORY_DATA,
                session,
                stage["emotion"],
            ),
            gr.update(
                value=dialogue_progress(STORY_DIALOGUE_DATA, session), visible=True
            ),
            dialogue_inner_state(STORY_DIALOGUE_DATA, dialogue_updated, focus),
            gr.update(visible=False, interactive=False),
            gr.update(value=exchange, visible=True),
            _format_state_subset(dialogue_updated, 3, important=True, previous_states=session["states"]),
            _format_state_subset(dialogue_updated, 3, important=False),
            gr.update(visible=False, interactive=False),
            gr.update(visible=True, value="繼續對話"),
            gr.update(visible=False),
        )

    final_option_id = option.get("final_option_id")
    if not final_option_id:
        raise gr.Error("最後一輪對話沒有對應的故事選項。")
    try:
        updated = apply_choice(STORY_DATA, dialogue_updated, final_option_id)
    except ValueError as exc:
        raise gr.Error(str(exc)) from exc
    latest = updated["choices"][-1]
    completed_scene_index = len(updated["choices"]) - 1
    next_label = "查看故事結局" if updated["finished"] else "進入下一關"
    outcome = f"""{exchange}

### 這一幕的落點

{latest['response']}

### 關係與處境的變化

{render_state_change_narrative(STORY_DATA, updated, latest)}
"""
    return (
        updated,
        _story_progress(updated, completed=True),
        render_character_meta(
            CHARACTERS_DATA,
            STORY_PRESENTATION_DATA,
            STORY_DATA,
            session,
            stage["emotion"],
        ),
        gr.update(value='<div class="dialogue-progress"><span>對話 3／3</span><strong>表態完成</strong></div>', visible=True),
        dialogue_inner_state(STORY_DIALOGUE_DATA, dialogue_updated, focus),
        gr.update(visible=False, interactive=False),
        gr.update(value=outcome, visible=True),
        _format_state_subset(updated, completed_scene_index, important=True, previous_states=session["states"]),
        _format_state_subset(updated, completed_scene_index, important=False),
        gr.update(visible=False, interactive=False),
        gr.update(visible=False),
        gr.update(visible=True, value=next_label),
    )


def continue_story_dialogue(
    session: dict[str, Any] | None,
) -> tuple[Any, ...]:
    if not session:
        raise gr.Error("找不到對話進度，請重新開始。")
    scene = current_scene(STORY_DATA, session)
    if scene and scene["id"] == "scene_7":
        if not session.get("departure", {}).get("waiting"):
            raise gr.Error("請先問清去路。")
        updated = {**session, "departure":{**session["departure"], "waiting":False}}
        return (updated, gr.skip(), gr.skip(), gr.update(value="園門將閉 · 辭行", visible=True),
                "門房留著一盞燈。「你若拿定了主意，我便替你把話帶到。」", gr.skip(),
                gr.update(choices=departure.choices(STORY_DIALOGUE_DATA["departure"], updated, scene),
                          value=None, visible=True, interactive=True), gr.update(value="", visible=False),
                gr.update(visible=True, interactive=False), gr.update(visible=False))
    if scene and scene["id"] == "scene_6":
        if not session.get("marriage", {}).get("waiting"):
            raise gr.Error("請先選擇由誰開口。")
        updated = {**session, "marriage": {**session["marriage"], "waiting": False}}
        return (
            updated, gr.skip(), gr.skip(), gr.update(value="婚議 · 定下條件", visible=True),
            "### 紅帖尚未落印\n\n長輩把印盒擱在桌邊。「方才的話我聽見了。如今，你自己想怎麼答？」", gr.skip(),
            gr.update(choices=marriage.choices(STORY_DIALOGUE_DATA["marriage"], updated, scene),
                      value=None, visible=True, interactive=True),
            gr.update(value="", visible=False), gr.update(visible=True, interactive=False), gr.update(visible=False),
        )
    if scene and scene["id"] == "scene_5":
        if not session.get("hearing", {}).get("waiting"):
            raise gr.Error("請先選擇要問的事。")
        updated = {**session, "hearing": {**session["hearing"], "waiting": False}}
        return (
            updated, gr.skip(), gr.skip(),
            gr.update(value="青禾案 · " + hearing.stage(updated), visible=True),
            hearing.prompt(updated), gr.skip(),
            gr.update(choices=_hearing_choices(updated, scene), value=None, visible=True, interactive=True),
            gr.update(value="", visible=False), gr.update(visible=True, interactive=False),
            gr.update(visible=False),
        )
    try:
        updated = continue_dialogue(STORY_DIALOGUE_DATA, session)
    except ValueError as exc:
        raise gr.Error(str(exc)) from exc
    stage = current_character_stage(STORY_DIALOGUE_DATA, updated)
    profile = get_profile(CHARACTER_STORY_PROFILES, updated["character_id"])
    focus = profile["scene_overlays"]["scene_4"]["focus"]
    return (
        updated,
        f"花影浮沉 · 第 4／{STORY_SCENE_COUNT} 幕 · 對話仍在進行",
        render_character_meta(
            CHARACTERS_DATA,
            STORY_PRESENTATION_DATA,
            STORY_DATA,
            updated,
            stage["emotion"],
        ),
        gr.update(
            value=dialogue_progress(STORY_DIALOGUE_DATA, updated), visible=True
        ),
        dialogue_prompt(STORY_DIALOGUE_DATA, updated),
        dialogue_inner_state(STORY_DIALOGUE_DATA, updated, focus),
        gr.update(
            choices=dialogue_choices(STORY_DIALOGUE_DATA, updated),
            value=None,
            visible=True,
            interactive=True,
        ),
        gr.update(value="", visible=False),
        gr.update(visible=True, interactive=False),
        gr.update(visible=False),
    )


def inline_reply(choice, session):
    """一次事件送出玩家台詞、接住回話，再把本幕下一輪選項放回對話框。"""
    if not session or not choice:
        return tuple(gr.skip() for _ in range(10))
    scene = current_scene(STORY_DATA, session)
    if not scene:
        return tuple(gr.skip() for _ in range(10))
    labels = {key:label for label, key in _story_scene_parts(session)[-1]["choices"]}
    if choice not in labels:
        return tuple(gr.skip() for _ in range(10))
    scene_id = scene["id"]
    opening = next((row for row in early_options(scene_id, session) if row["id"] == choice), None)
    if opening:
        stages = {**session.get("early_rounds", {}), scene_id: choice}
        clues = list(session["clues"])
        exchange = (f'<div class="user-speech"><span>你</span><blockquote>「{escape(opening["line"])}」'
                    f'</blockquote></div>\n\n{opening["reply"]}')
        if "clue" in opening:
            clues.append(opening["clue"])
            exchange += "\n\n**收起線索**　" + STORY_DIALOGUE_DATA["keepsakes"][opening["clue"]]
        exchange += "\n\n" + STORY_DIALOGUE_DATA["early"][scene_id]["next"]
        updated = {**session, "early_rounds": stages, "clues": clues,
                   "flags": [*session["flags"], choice],
                   "conversation": {"scene": scene_id, "turns": [exchange]}}
        parts = _story_scene_parts(updated)
        return (updated, gr.skip(), gr.skip(), gr.update(value="對話 2／2", visible=True),
                parts[7], parts[-1], gr.update(value=exchange, visible=True), gr.skip(),
                gr.skip(), gr.update(visible=False))
    result = confirm_story_choice(choice, session)
    updated, progress, meta, phase, inner, options, outcome, key_states, other = result[:9]
    exchange = outcome["value"]
    # 第四幕本身以完整的雙方對話呈現；其他幕把本次所選原句接在回應之前。
    if scene["id"] != "scene_4":
        line = labels[choice].split(" —— ")[0].strip("「」")
        if "你的回應" in exchange:
            exchange = exchange.split("\n\n", 1)[-1]
        if exchange.startswith("### 本次選擇的直接結果"):
            exchange = exchange.split("\n\n", 2)[-1]
        exchange = f'<div class="user-speech"><span>你</span><blockquote>「{escape(line)}」</blockquote></div>\n\n{exchange}'
    previous = session.get("conversation", {})
    turns = previous.get("turns", []) if previous.get("scene") == scene["id"] else []
    turns = [*turns, exchange]
    if result[10].get("visible"):
        follow = continue_story_dialogue(updated)
        updated, progress, meta, phase, prompt, inner, options = follow[:7]
        options["choices"] = spoken_choices(options["choices"])
        turns.append(prompt)
    updated["conversation"] = {"scene":scene["id"], "turns":turns}
    return (updated, progress, meta, phase, inner, options, gr.update(value="\n\n".join(turns), visible=True),
            key_states, other, result[-1])


def advance_story(
    session: dict[str, Any] | None,
    rankings: list[dict[str, Any]],
    style_state: dict[str, str],
) -> tuple[Any, ...]:
    if not session:
        raise gr.Error("找不到故事進度，請重新開始。")
    if session["finished"]:
        ending_text = format_story_ending(
            STORY_DATA,
            session,
            get_profile(CHARACTER_STORY_PROFILES, session["character_id"]),
        )
        return (
            gr.update(visible=False),
            gr.update(visible=True),
            ending_text,
            *(gr.skip() for _ in range(15)),  # The finished scene stays hidden.
            story_background_path(STORY_PRESENTATION_DATA, session["choices"][-1]["scene_id"], PROJECT_ROOT),
            _character_image(session["character_id"]),
            gr.update(visible=False),
        )

    scene = current_scene(STORY_DATA, session)
    if scene is None:
        raise gr.Error("找不到下一個故事場景。")
    return (
        gr.update(visible=True),
        gr.update(visible=False),
        "",
        _story_progress(session),
        *_story_scene_parts(session),
        gr.update(value="", visible=False),
        _format_state_subset(session, session["scene_index"], important=True),
        _format_state_subset(session, session["scene_index"], important=False),
        gr.update(visible=False),
        gr.skip(), gr.skip(), gr.update(visible=False),
    )


def advance_with_album(session, rankings, style_state, unlocked_endings) -> tuple[Any, ...]:
    page = advance_story(session, rankings, style_state)
    if not session["finished"]:
        return (*page, gr.skip(), gr.skip())
    album = list(dict.fromkeys([*(unlocked_endings or []), session["ending"]]))
    titles = STORY_DATA["endings"]
    return (*page, album, render_ending_album(titles, album, session["ending"]))


def open_reflection(
    session: dict[str, Any] | None,
    rankings: list[dict[str, Any]],
    style_state: dict[str, str],
) -> tuple[Any, ...]:
    if not session or not session["finished"] or not rankings or rankings[0]["id"] != session["character_id"]:
        raise gr.Error("請先完成本次故事，再回看選擇。")
    def asset_url(path):
        return "./gradio_api/file=" + quote(Path(path).as_posix(), safe="/:") if path else ""

    images = {item["scene_id"]: asset_url(story_background_path(STORY_PRESENTATION_DATA, item["scene_id"], PROJECT_ROOT))
              for item in session["choices"]}
    text = format_final_feedback(STORY_DATA, session, rankings, style_state["name"],
                                 asset_url(_character_image(session["character_id"])), images)
    return gr.update(visible=False), gr.update(visible=True), text


def reset_application() -> tuple[Any, ...]:
    """回到首頁並清除所有問卷、分析與故事狀態。"""
    return (
        gr.update(visible=True),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        0,
        blank_answers(QUESTION_COUNT),
        {},
        [],
        {},
        None,
        gr.update(value=FIRST_CHARACTER_ID),
        format_character_detail(CHARACTERS_DATA, FIRST_CHARACTER_ID),
        _character_image(FIRST_CHARACTER_ID),
        "",
        _character_image(FIRST_CHARACTER_ID),
        None,
        None,
        gr.update(visible=False), "", None, None,
        *_question_component_values(0, blank_answers(QUESTION_COUNT)),
    )


def build_app() -> gr.Blocks:
    gr.set_static_paths(paths=[ASSET_DIR / "story", ASSET_DIR / "characters"])
    character_choices = [
        (character["name"], character["id"])
        for character in CHARACTERS_DATA["characters"]
    ]
    initial_answers = blank_answers(QUESTION_COUNT)
    initial_question = question_view(QUESTIONS_DATA, 0, initial_answers)

    with gr.Blocks(title="紅樓夢互動式人物探索系統") as demo:
        quiz_index_state = gr.State(0)
        quiz_answers_state = gr.State(initial_answers)
        user_scores_state = gr.State({})
        rankings_state = gr.State([])
        style_state = gr.State({})
        story_session_state = gr.State(None)
        unlocked_endings = gr.State([])

        with gr.Column(visible=True, elem_classes=["home-full"]) as home_scene:
            with gr.Column(elem_classes=["hero"]):
                gr.Image(
                    value=COVER_IMAGE,
                    label="紅樓夢六位主要人物",
                    show_label=False,
                    interactive=False,
                    container=False,
                    elem_classes=["cover-art"],
                )
                gr.Markdown(
                    """# 紅樓夢互動式人物探索系統

透過情境選擇探索你與《紅樓夢》人物的特徵相似性，並進入一段關於人際關係、家族責任與個人選擇的互動故事。
""",
                    elem_classes=["prose"],
                )
                start_button = gr.Button("開始探索", variant="primary", size="lg")

        with gr.Column(visible=False, elem_id="quiz-scene", elem_classes=["scene-shell"]) as quiz_scene:
            with gr.Column(elem_classes=["quiz-sheet"]):
                quiz_progress = gr.HTML(_quiz_masthead(0, initial_question["progress"]), apply_default_css=False)
                with gr.Row(elem_id="quiz-spread"):
                    with gr.Column(scale=4, min_width=235):
                        quiz_question = gr.Markdown(f"## {initial_question['text']}", elem_classes=["quiz-prompt"])
                    with gr.Column(scale=5, min_width=260):
                        quiz_choice = gr.Radio(
                            choices=initial_question["choices"], value=None,
                            label="選擇最接近你直覺的回應", elem_id="quiz-choice",
                        )
                with gr.Row(elem_classes=["quiz-foot"]):
                    quiz_hint = gr.Markdown()
                    quiz_previous_button = gr.Button("上一題", visible=False)
                    quiz_next_button = gr.Button("下一題", variant="primary", interactive=False)
                    quiz_finish_button = gr.Button("完成問卷", variant="primary", visible=False)

        with gr.Column(visible=False, elem_classes=["scene-shell"]) as analysis_scene:
            gr.Markdown("# 分析結果\n\n這一頁只呈現本次情境選擇所顯示的傾向。")
            with gr.Row():
                analysis_output = gr.Markdown()
                score_plot = gr.Plot(label="五項特徵分布")
            view_matches_button = gr.Button("查看人物配對", variant="primary")

        with gr.Column(visible=False, elem_id="match-scene", elem_classes=["scene-shell"]) as character_scene:
            character_selector = gr.Dropdown(
                choices=character_choices,
                value=FIRST_CHARACTER_ID,
                label="查看其他人物",
                interactive=True,
                visible=False,
            )
            with gr.Row(equal_height=False, elem_id="match-leaf"):
                with gr.Column(scale=4, min_width=210):
                    character_image = gr.Image(
                        value=_character_image(FIRST_CHARACTER_ID),
                        label="人物立繪",
                        show_label=False,
                        interactive=False,
                        container=False,
                        buttons=[], elem_id="match-portrait",
                    )
                with gr.Column(scale=5, min_width=245, elem_id="match-copy"):
                    top_rankings_output = gr.HTML(apply_default_css=False)
                    character_detail = gr.HTML(
                        format_character_detail(CHARACTERS_DATA, FIRST_CHARACTER_ID), apply_default_css=False
                    )
                    with gr.Row(elem_id="match-actions"):
                        enter_story_button = gr.Button("進入故事", variant="primary")
                        restart_from_character = gr.Button("重新開始")

        with gr.Column(visible=False, elem_classes=["scene-shell"]) as story_intro_scene:
            with gr.Row(equal_height=False):
                with gr.Column(scale=2, min_width=280):
                    story_intro_character_image = gr.Image(
                        value=_character_image(FIRST_CHARACTER_ID),
                        label="本次主要互動人物",
                        show_label=True,
                        interactive=False,
                        elem_classes=["character-art"],
                    )
                with gr.Column(scale=3, min_width=420):
                    story_intro_output = gr.Markdown()
            with gr.Row():
                back_to_characters_button = gr.Button("返回人物探索")
                start_story_button = gr.Button("開始故事", variant="primary")

        with gr.Column(
            visible=False,
            elem_id="story-scene",
            elem_classes=["scene-shell", "story-shell"],
        ) as story_scene:
            story_progress = gr.Markdown(elem_classes=["story-progress"])
            story_chapter = gr.Markdown(elem_classes=["chapter-heading"])
            story_background = gr.HTML(elem_id="scene-curtain-host", apply_default_css=False)
            story_narration = gr.Markdown(elem_classes=["story-narration"])
            with gr.Row(equal_height=False):
                with gr.Column(scale=2, min_width=280):
                    story_character_image = gr.Image(
                        value=None,
                        label="主要互動人物",
                        show_label=False,
                        interactive=False,
                        container=False,
                        elem_classes=["character-art", "story-character"],
                    )
                    story_key_states = gr.HTML(elem_id="portrait-states", apply_default_css=False)
                    with gr.Accordion("查看其他故事狀態", open=False):
                        story_other_states = gr.Markdown()
                with gr.Column(scale=3, min_width=420, elem_classes=["character-panel"]):
                    story_character_meta = gr.Markdown(elem_classes=["character-meta"])
                    story_dialogue_progress = gr.HTML(visible=False)
                    with gr.Column(elem_classes=["conversation-paper"]):
                        story_dialogue = gr.Markdown(elem_classes=["dialogue-box"])
                        story_outcome = gr.Markdown(visible=False, elem_classes=["outcome"], elem_id="conversation-log")
                        gr.HTML('<div class="reader-tools"><label><input type="checkbox" checked> 自動跟讀</label>'
                                '<button type="button">看最新 ↓</button></div>', elem_id="dialogue-reader-tools")
                        story_choice = gr.Radio(choices=[], label="你怎麼說？點選一句回應",
                                                elem_id="story-choice", interactive=False, elem_classes=["action-cards"])
                        advance_story_button = gr.Button("進入下一關", variant="primary", visible=False, elem_id="story-advance")
                    story_inner_state = gr.Markdown(elem_classes=["inner-state"])
                    with gr.Accordion("本幕中的其他人物", open=False):
                        story_related = gr.Markdown(elem_classes=["story-context"])

        with gr.Column(
            visible=False, elem_id="final-scene", elem_classes=["scene-shell"]
        ) as final_scene:
            ending_background = gr.Image(show_label=False, label="故事落幕之處", interactive=False,
                                         container=False, elem_classes=["story-background"])
            with gr.Row():
                ending_portrait = gr.Image(show_label=False, label="臨別的人物", interactive=False,
                                           container=False, height=280, scale=1)
                with gr.Column(scale=3):
                    ending_feedback = gr.Markdown(elem_classes=["story-narration"])
                    with gr.Accordion("結局簿", open=True):
                        album_text = gr.HTML(apply_default_css=False)
                    to_reflection = gr.Button("繼續查看分析", variant="primary")

        with gr.Column(visible=False, elem_id="reflection-analysis", elem_classes=["scene-shell"]) as reflection_scene:
            final_feedback = gr.HTML(apply_default_css=False)
            restart_from_final = gr.Button("重新開始", variant="primary")

        question_outputs = [
            quiz_index_state,
            quiz_answers_state,
            quiz_progress,
            quiz_question,
            quiz_choice,
            quiz_previous_button,
            quiz_next_button,
            quiz_finish_button,
            quiz_hint,
        ]
        quiz_choice.input(fn=quiz_controls, inputs=[quiz_choice, quiz_index_state, quiz_answers_state],
                         outputs=[quiz_next_button, quiz_finish_button, quiz_hint],
                         show_progress="hidden", trigger_mode="always_last")
        start_button.click(
            fn=start_exploration,
            outputs=[
                home_scene,
                quiz_scene,
                *question_outputs,
                user_scores_state,
                rankings_state,
                style_state,
                story_session_state,
            ],
        )
        quiz_next_button.click(
            fn=go_to_next_question,
            inputs=[quiz_choice, quiz_index_state, quiz_answers_state],
            outputs=question_outputs,
        )
        quiz_previous_button.click(
            fn=go_to_previous_question,
            inputs=[quiz_choice, quiz_index_state, quiz_answers_state],
            outputs=question_outputs,
        )
        quiz_finish_button.click(
            fn=finish_questionnaire,
            inputs=[quiz_choice, quiz_index_state, quiz_answers_state],
            outputs=[
                quiz_scene,
                analysis_scene,
                quiz_answers_state,
                user_scores_state,
                rankings_state,
                style_state,
                analysis_output,
                score_plot,
                character_selector,
                top_rankings_output,
                character_detail,
                character_image,
                quiz_hint,
            ],
            show_progress="minimal", show_progress_on=quiz_hint,
        )
        view_matches_button.click(
            fn=view_matches, inputs=[quiz_answers_state, rankings_state],
            outputs=[analysis_scene, character_scene],
        )
        character_selector.change(
            fn=update_character_detail,
            inputs=[character_selector, user_scores_state],
            outputs=[character_detail, character_image],
        )
        enter_story_button.click(
            fn=open_story_intro_for_match,
            inputs=[rankings_state, style_state],
            outputs=[
                character_scene,
                story_intro_scene,
                story_intro_output,
                story_intro_character_image,
            ],
        )
        back_to_characters_button.click(
            fn=lambda: (gr.update(visible=False), gr.update(visible=True)),
            outputs=[story_intro_scene, character_scene],
        )
        start_story_event = start_story_button.click(
            fn=begin_story_for_match,
            inputs=rankings_state,
            outputs=[
                story_intro_scene,
                story_scene,
                story_session_state,
                story_progress,
                story_chapter,
                story_background,
                story_narration,
                story_character_image,
                story_character_meta,
                story_dialogue_progress,
                story_dialogue,
                story_inner_state,
                story_related,
                story_choice,
                story_key_states,
                story_other_states,
                story_outcome,
                advance_story_button,
            ],
        )
        start_story_event.then(fn=None, js=STORY_ENTER_JS, queue=False)
        reply_event = story_choice.input(
            fn=inline_reply, inputs=[story_choice, story_session_state],
            outputs=[story_session_state, story_progress, story_character_meta, story_dialogue_progress,
                     story_inner_state, story_choice, story_outcome, story_key_states, story_other_states,
                     advance_story_button], trigger_mode="once", show_progress="hidden",
        )
        reply_event.success(fn=None, queue=False, js=DIALOGUE_READER_JS)
        advance_story_event = advance_story_button.click(
            fn=advance_with_album,
            inputs=[story_session_state, rankings_state, style_state, unlocked_endings],
            outputs=[
                story_scene,
                final_scene,
                ending_feedback,
                story_progress,
                story_chapter,
                story_background,
                story_narration,
                story_character_image,
                story_character_meta,
                story_dialogue_progress,
                story_dialogue,
                story_inner_state,
                story_related,
                story_choice,
                story_outcome,
                story_key_states,
                story_other_states,
                advance_story_button,
                ending_background, ending_portrait, reflection_scene,
                unlocked_endings, album_text,
            ],
            js=STORY_FADE_OUT_JS,
        )
        advance_story_event.then(fn=None, js=STORY_ENTER_JS, queue=False)
        to_reflection.click(
            fn=open_reflection, inputs=[story_session_state, rankings_state, style_state],
            outputs=[final_scene, reflection_scene, final_feedback],
        ).then(fn=None, js=STORY_ENTER_JS, queue=False)

        reset_outputs = [
            home_scene,
            quiz_scene,
            analysis_scene,
            character_scene,
            story_intro_scene,
            story_scene,
            final_scene,
            quiz_index_state,
            quiz_answers_state,
            user_scores_state,
            rankings_state,
            style_state,
            story_session_state,
            character_selector,
            character_detail,
            character_image,
            final_feedback,
            story_intro_character_image,
            story_background,
            story_character_image,
            reflection_scene, ending_feedback, ending_background, ending_portrait,
            *question_outputs[2:],
        ]
        restart_from_character.click(fn=reset_application, outputs=reset_outputs)
        restart_from_final.click(fn=reset_application, outputs=reset_outputs)

    return demo


if __name__ == "__main__":
    app = build_app()
    app.launch(
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True,
        theme=gr.themes.Soft(primary_hue="red", secondary_hue="amber"),
        css=APP_CSS,
    )

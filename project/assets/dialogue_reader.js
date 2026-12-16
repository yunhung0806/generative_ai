() => {
  // Each exchange invokes this hook. Keep a single reader while Gradio updates the paper.
  if (!window.storyDialogueReader) {
    let frame = 0;
    const tools = () => document.getElementById("dialogue-reader-tools");
    const toggle = () => tools()?.querySelector("input");
    const visible = element => element && element.getClientRects().length > 0;
    const stop = () => cancelAnimationFrame(frame);
    function read(jump = false) {
      stop();
      if (!jump && !toggle()?.checked) return;
      const instant = jump || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      let last = null;
      function step(now) {
        const log = document.getElementById("conversation-log");
        if (!visible(log)) return;
        const distance = instant ? Infinity : Math.max(1, Math.min(48, now - (last ?? now)) * 0.28);
        last = now;
        const next = [document.getElementById("story-choice"), document.getElementById("story-advance")].find(visible);
        const unread = log.scrollHeight - log.clientHeight - log.scrollTop;
        if (unread > 1) {
          log.scrollTop += Math.min(distance, unread);
        }
        // First bring the new lines into view, then reveal the next replies on short screens.
        const box = log.getBoundingClientRect();
        const margin = 24;
        const reading = !instant && unread > 1;
        const target = reading || !next ? box : next.getBoundingClientRect();
        let delta = Math.min(target.top - margin, target.bottom - innerHeight + margin);
        if (reading && box.bottom < margin) delta = box.top - margin;
        else delta = Math.max(0, delta);
        const before = window.scrollY;
        if (Math.abs(delta) > 1) window.scrollBy({top: Math.sign(delta) * Math.min(Math.abs(delta), distance), behavior:"instant"});
        if (!instant && (reading || Math.abs(window.scrollY - before) >= 1)) frame = requestAnimationFrame(step);
      }
      frame = requestAnimationFrame(step);
    }
    function manual() {
      if (!visible(document.getElementById("conversation-log"))) return;
      stop();
      if (toggle()) toggle().checked = false;
    }
    window.addEventListener("wheel", manual, {passive:true});
    window.addEventListener("touchmove", manual, {passive:true});
    window.addEventListener("pointerdown", event => {
      const log = document.getElementById("conversation-log");
      if (log?.contains(event.target) || event.clientX >= document.documentElement.clientWidth) manual();
    });
    window.addEventListener("keydown", event => {
      if (["ArrowUp","ArrowDown","PageUp","PageDown","Home","End"," "].includes(event.key)
          && !event.target.closest("input, button, label")) manual();
    });
    document.addEventListener("change", event => {
      if (event.target === toggle()) read();
    });
    document.addEventListener("click", event => {
      if (event.target.closest("#dialogue-reader-tools button")) read(true);
    });
    window.storyDialogueReader = {read, stop};
  }
  window.storyDialogueReader.read();
  return [];
}

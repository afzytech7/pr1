/* AMS Assistant chatbot widget — talks to Flask /chat (Gemini when GEMINI_API_KEY is set, else local KB) */
(function () {
  "use strict";
  const fab = document.getElementById("chatFab"), panel = document.getElementById("chatPanel"),
        body = document.getElementById("chatBody"), form = document.getElementById("chatForm"),
        input = document.getElementById("chatText"), closeBtn = document.getElementById("chatClose"),
        icon = document.getElementById("chatFabIcon"), chips = document.getElementById("chatChips"),
        status = document.getElementById("chatStatus");

  const geminiOn = document.body.dataset.gemini === "1";
  if (status) status.textContent = geminiOn ? "● Online — powered by Gemini AI" : "● Online — answers instantly";

  let history = [], greeted = false, busy = false;
  const scrollDown = () => body.scrollTo({ top: body.scrollHeight, behavior: "smooth" });

  function add(text, sender) {
    const div = document.createElement("div");
    div.className = "msg " + sender; div.textContent = text;
    body.appendChild(div); scrollDown();
    return div;
  }

  function typing(show) {
    let el = document.getElementById("typingMsg");
    if (show && !el) {
      el = document.createElement("div");
      el.id = "typingMsg"; el.className = "msg bot typing";
      el.innerHTML = "<span></span><span></span><span></span>";
      body.appendChild(el); scrollDown();
    } else if (!show && el) el.remove();
  }

  async function send(text) {
    if (!text.trim() || busy) return;
    busy = true;
    add(text, "user");
    history.push({ sender: "user", text });
    typing(true);
    try {
      const res = await fetch("/chat", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, history: history.slice(0, -1) })
      });
      const out = await res.json();
      const reply = out.reply || "Sorry, I couldn't process that. Please try again or call our admissions helpline.";
      typing(false); add(reply, "bot");
      history.push({ sender: "bot", text: reply });
    } catch (e) {
      typing(false);
      add("⚠️ Connection issue. Please check your internet, or call admissions at +91 98765 43210.", "bot");
    } finally { busy = false; input.focus(); }
  }

  function open() {
    panel.classList.add("open"); fab.classList.add("open");
    icon.textContent = "✕"; panel.setAttribute("aria-hidden", "false");
    if (!greeted) {
      greeted = true;
      setTimeout(() => add("Hi! 👋 I'm the AMS Assistant from AMS College of Engineering.\n\nAsk me about courses & seats, fees, scholarships, admissions, placements or hostel life!", "bot"), 350);
    }
    setTimeout(() => input.focus(), 300);
  }
  function close() {
    panel.classList.remove("open"); fab.classList.remove("open");
    icon.textContent = "💬"; panel.setAttribute("aria-hidden", "true");
  }
  const toggle = () => panel.classList.contains("open") ? close() : open();

  fab.addEventListener("click", toggle);
  closeBtn.addEventListener("click", close);
  form.addEventListener("submit", e => { e.preventDefault(); send(input.value); input.value = ""; });
  chips.addEventListener("click", e => {
    const b = e.target.closest("button"); if (!b) return;
    send(b.textContent.replace(/^[^\w]+/, "").trim());
  });

  /* Entrance bump so visitors notice the chatbot */
  setTimeout(() => { fab.classList.add("bump"); setTimeout(() => fab.classList.remove("bump"), 600); }, 2500);

  /* Public API used by "Ask AI" buttons on course cards */
  window.AMSChat = { open, close, ask: q => { open(); setTimeout(() => send(q), 450); } };
})();

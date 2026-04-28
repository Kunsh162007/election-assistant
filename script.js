/* ElectoGuide — Frontend Script */

(function () {
  "use strict";

  // ── State ──
  let sessionId = "session_" + Math.random().toString(36).substring(2, 10);
  let isLoading = false;

  // ── DOM ──
  const chatWindow = document.getElementById("chatWindow");
  const chatInput = document.getElementById("chatInput");
  const sendBtn = document.getElementById("sendBtn");
  const typingIndicator = document.getElementById("typingIndicator");
  const navBtns = document.querySelectorAll(".nav-btn");
  const views = document.querySelectorAll(".view");

  // ── View Switching ──
  function switchView(viewId) {
    views.forEach((v) => v.classList.remove("active"));
    navBtns.forEach((b) => b.classList.remove("active"));

    const targetView = document.getElementById("view-" + viewId);
    const targetBtn = document.querySelector(`.nav-btn[data-view="${viewId}"]`);

    if (targetView) targetView.classList.add("active");
    if (targetBtn) targetBtn.classList.add("active");
  }

  navBtns.forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  // CTA buttons inside views
  document.querySelectorAll(".cta-btn[data-view]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  // ── Quick Topics ──
  document.querySelectorAll(".topic-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      const query = chip.dataset.query;
      if (query && !isLoading) {
        switchView("chat");
        // Small delay to let view transition happen
        setTimeout(() => {
          chatInput.value = query;
          sendMessage();
        }, 100);
      }
    });
  });

  // ── Chat ──
  function sendMessage() {
    const text = chatInput.value.trim();
    if (!text || isLoading) return;

    chatInput.value = "";
    resizeInput();
    appendMessage("user", text);
    showTyping(true);
    isLoading = true;
    sendBtn.disabled = true;

    fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: text, session_id: sessionId }),
    })
      .then((res) => res.json())
      .then((data) => {
        showTyping(false);
        if (data.error) {
          appendMessage("bot", "⚠️ " + data.error, true);
        } else {
          appendMessage("bot", data.response);
        }
      })
      .catch((err) => {
        showTyping(false);
        appendMessage(
          "bot",
          "⚠️ Connection error. Please check your internet and try again.",
          true
        );
        console.error("Chat error:", err);
      })
      .finally(() => {
        isLoading = false;
        sendBtn.disabled = false;
        chatInput.focus();
      });
  }

  function appendMessage(role, text, isError = false) {
    const div = document.createElement("div");
    div.className =
      "message " +
      (role === "user" ? "user-message" : "bot-message") +
      (isError ? " error-message" : "");

    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.textContent = role === "user" ? "You" : "🗳️";

    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";
    bubble.innerHTML = formatText(text);

    div.appendChild(avatar);
    div.appendChild(bubble);
    chatWindow.appendChild(div);
    scrollToBottom();
  }

  // ── Text Formatter (simple markdown-like) ──
  function formatText(text) {
    // Escape HTML
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    // Bold **text**
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");

    // Italic *text*
    html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");

    // Headers ### and ##
    html = html.replace(/^### (.+)$/gm, "<h4>$1</h4>");
    html = html.replace(/^## (.+)$/gm, "<h3>$1</h3>");

    // Bullet lists
    html = html.replace(/^[•\-\*] (.+)$/gm, "<li>$1</li>");
    html = html.replace(/(<li>.*<\/li>\n?)+/gs, "<ul>$&</ul>");

    // Numbered lists
    html = html.replace(/^\d+\. (.+)$/gm, "<li>$1</li>");

    // Code `inline`
    html = html.replace(/`([^`]+)`/g, "<code>$1</code>");

    // Line breaks → paragraphs
    const lines = html.split(/\n\n+/);
    html = lines
      .map((line) => {
        line = line.trim();
        if (!line) return "";
        if (line.startsWith("<h") || line.startsWith("<ul") || line.startsWith("<ol")) {
          return line;
        }
        return "<p>" + line.replace(/\n/g, "<br/>") + "</p>";
      })
      .filter(Boolean)
      .join("");

    return html;
  }

  function showTyping(show) {
    typingIndicator.classList.toggle("hidden", !show);
    if (show) scrollToBottom();
  }

  function scrollToBottom() {
    requestAnimationFrame(() => {
      chatWindow.scrollTop = chatWindow.scrollHeight;
    });
  }

  // ── Input Handlers ──
  sendBtn.addEventListener("click", sendMessage);

  chatInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  });

  chatInput.addEventListener("input", resizeInput);

  function resizeInput() {
    chatInput.style.height = "auto";
    chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
  }

  // ── Init ──
  chatInput.focus();
})();

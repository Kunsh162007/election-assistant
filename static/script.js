/* ElectoGuide — Enhanced Frontend Script */

(function () {
  "use strict";

  // ── State ──
  let sessionId = "session_" + Math.random().toString(36).substring(2, 10);
  let isLoading = false;
  let isOffline = !navigator.onLine;

  // Quiz State
  let currentQuizStep = 0;
  let quizAnswers = {};
  const quizData = window.__QUIZ_DATA__ || [];

  // ── DOM Elements ──
  const chatWindow = document.getElementById("chatWindow");
  const chatInput = document.getElementById("chatInput");
  const sendBtn = document.getElementById("sendBtn");
  const typingIndicator = document.getElementById("typingIndicator");
  const navBtns = document.querySelectorAll(".nav-btn");
  const views = document.querySelectorAll(".view");
  const themeToggle = document.getElementById("themeToggle");
  const charCounter = document.getElementById("charCounter");
  const offlineBanner = document.getElementById("offlineBanner");
  const clearBtn = document.getElementById("clearBtn");
  const exportBtn = document.getElementById("exportBtn");

  // Quiz Elements
  const quizIntro = document.getElementById("quizIntro");
  const quizActive = document.getElementById("quizActive");
  const quizResults = document.getElementById("quizResults");
  const quizStartBtn = document.getElementById("quizStartBtn");
  const quizQuestionText = document.getElementById("quizQuestionText");
  const quizOptions = document.getElementById("quizOptions");
  const quizPrevBtn = document.getElementById("quizPrevBtn");
  const quizNextBtn = document.getElementById("quizNextBtn");
  const quizProgressBar = document.getElementById("quizProgressBar");
  const quizStepLabel = document.getElementById("quizStepLabel");

  // ── Initialization ──
  initTheme();
  setupEventListeners();
  checkNetworkStatus();

  window.addEventListener('online', checkNetworkStatus);
  window.addEventListener('offline', checkNetworkStatus);

  function checkNetworkStatus() {
    isOffline = !navigator.onLine;
    offlineBanner.classList.toggle('hidden', !isOffline);
    if (isOffline) {
      appendMessage("bot", "⚠️ You are currently offline. ElectoGuide needs an internet connection to answer questions.", true);
    }
  }

  // ── Theme Management ──
  function initTheme() {
    const savedTheme = localStorage.getItem("theme");
    const prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    
    if (savedTheme === "dark" || (!savedTheme && prefersDark)) {
      document.documentElement.setAttribute("data-theme", "dark");
    } else {
      document.documentElement.setAttribute("data-theme", "light");
    }
  }

  themeToggle.addEventListener("click", () => {
    const current = document.documentElement.getAttribute("data-theme");
    const next = current === "light" ? "dark" : "light";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
  });

  // ── View Switching ──
  function switchView(viewId) {
    views.forEach((v) => v.classList.remove("active"));
    navBtns.forEach((b) => b.classList.remove("active"));

    const targetView = document.getElementById("view-" + viewId);
    const targetBtn = document.querySelector(`.nav-btn[data-view="${viewId}"]`);

    if (targetView) targetView.classList.add("active");
    if (targetBtn) targetBtn.classList.add("active");

    // Trigger animations for timeline/about
    if (viewId === 'timeline' || viewId === 'about') {
      setTimeout(() => {
        const reveals = targetView.querySelectorAll('.reveal-item');
        reveals.forEach((el, index) => {
          setTimeout(() => el.classList.add('visible'), index * 100);
        });
      }, 50);
    }

    if (viewId === 'chat') {
      chatInput.focus();
    }
  }

  function setupEventListeners() {
    navBtns.forEach((btn) => {
      btn.addEventListener("click", () => switchView(btn.dataset.view));
    });

    // Dynamic CTA buttons
    document.body.addEventListener("click", (e) => {
      const ctaBtn = e.target.closest('[data-view]');
      if (ctaBtn && !ctaBtn.classList.contains('nav-btn')) {
        switchView(ctaBtn.dataset.view);
      }
    });

    // Quick Topics
    document.querySelectorAll(".topic-chip").forEach((chip) => {
      chip.addEventListener("click", () => {
        const query = chip.dataset.query;
        if (query && !isLoading && !isOffline) {
          switchView("chat");
          setTimeout(() => {
            chatInput.value = query;
            updateCharCount();
            sendMessage();
          }, 100);
        }
      });
    });

    // Chat Input
    sendBtn.addEventListener("click", sendMessage);
    
    chatInput.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });

    chatInput.addEventListener("input", () => {
      resizeInput();
      updateCharCount();
    });

    // Chat Actions
    clearBtn.addEventListener("click", clearChat);
    exportBtn.addEventListener("click", exportChat);

    // Quiz Navigation
    quizStartBtn.addEventListener("click", startQuiz);
    quizPrevBtn.addEventListener("click", () => renderQuizStep(currentQuizStep - 1));
    quizNextBtn.addEventListener("click", handleQuizNext);
    
    document.getElementById("quizRetakeBtn").addEventListener("click", () => {
      quizAnswers = {};
      quizResults.classList.add("hidden");
      startQuiz();
    });

    document.getElementById("quizShareBtn").addEventListener("click", () => {
      if (navigator.share) {
        navigator.share({
          title: 'My Voter Readiness Score',
          text: `I just checked my voter readiness on ElectoGuide! Check yours too.`,
          url: window.location.href,
        }).catch(console.error);
      } else {
        alert("Share feature not supported on this browser.");
      }
    });
  }

  // ── Chat Functions ──
  function updateCharCount() {
    const len = chatInput.value.length;
    charCounter.textContent = `${len} / 2000`;
    if (len > 1900) charCounter.style.color = "var(--red)";
    else charCounter.style.color = "";
  }

  function resizeInput() {
    chatInput.style.height = "auto";
    chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + "px";
  }

  function clearChat() {
    if (confirm("Are you sure you want to clear the conversation?")) {
      // Keep only welcome message
      const welcome = chatWindow.querySelector('.welcome-message');
      chatWindow.innerHTML = '';
      if (welcome) chatWindow.appendChild(welcome);
      
      // Reset session
      sessionId = "session_" + Math.random().toString(36).substring(2, 10);
      
      fetch("/api/clear", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: sessionId })
      }).catch(console.error);
    }
  }

  function exportChat() {
    window.print(); // Simple PDF export via browser
  }

  function sendMessage() {
    const text = chatInput.value.trim();
    if (!text || isLoading) return;
    if (isOffline) {
      alert("You are offline. Please reconnect to send messages.");
      return;
    }

    chatInput.value = "";
    resizeInput();
    updateCharCount();
    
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
        appendMessage("bot", "⚠️ Connection error. Please check your internet and try again.", true);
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
    div.className = "message " + (role === "user" ? "user-message" : "bot-message") + (isError ? " error-message" : "");

    const avatar = document.createElement("div");
    avatar.className = "msg-avatar";
    avatar.textContent = role === "user" ? "You" : "🗳️";

    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";
    bubble.innerHTML = formatText(text);

    // Add copy action for bot messages
    if (role === "bot" && !isError) {
      const actions = document.createElement("div");
      actions.className = "msg-actions";
      const copyBtn = document.createElement("button");
      copyBtn.className = "msg-action-btn";
      copyBtn.innerHTML = "📋 Copy";
      copyBtn.title = "Copy message";
      copyBtn.onclick = () => {
        navigator.clipboard.writeText(text);
        copyBtn.innerHTML = "✅ Copied";
        setTimeout(() => copyBtn.innerHTML = "📋 Copy", 2000);
      };
      actions.appendChild(copyBtn);
      bubble.appendChild(actions);
    }

    div.appendChild(avatar);
    div.appendChild(bubble);
    chatWindow.appendChild(div);
    scrollToBottom();
  }

  // ── Text Formatter (Markdown to HTML) ──
  function formatText(text) {
    let html = text
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

    // Bold, Italic, Code
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");
    html = html.replace(/`([^`]+)`/g, "<code>$1</code>");

    // Links
    html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');

    // Headers
    html = html.replace(/^### (.+)$/gm, "<h4>$1</h4>");
    html = html.replace(/^## (.+)$/gm, "<h3>$1</h3>");

    // Numbered lists (wrap in ol)
    if (html.match(/^\d+\. /m)) {
      html = html.replace(/(^\d+\. .+$\n?)+/gm, match => {
        const items = match.trim().split('\n').map(item => `<li>${item.replace(/^\d+\.\s*/, '')}</li>`).join('');
        return `<ol>${items}</ol>`;
      });
    }

    // Bullet lists (wrap in ul)
    if (html.match(/^[\*\-] /m)) {
      html = html.replace(/(^[\*\-] .+$\n?)+/gm, match => {
        const items = match.trim().split('\n').map(item => `<li>${item.replace(/^[\*\-]\s*/, '')}</li>`).join('');
        return `<ul>${items}</ul>`;
      });
    }

    // Paragraphs
    const lines = html.split(/\n\n+/);
    html = lines.map(line => {
      line = line.trim();
      if (!line) return "";
      if (line.startsWith("<h") || line.startsWith("<ul") || line.startsWith("<ol")) return line;
      return "<p>" + line.replace(/\n/g, "<br/>") + "</p>";
    }).filter(Boolean).join("");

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

  // ── Quiz Logic ──
  function startQuiz() {
    if (quizData.length === 0) return;
    quizIntro.classList.add("hidden");
    quizActive.classList.remove("hidden");
    quizAnswers = {};
    renderQuizStep(0);
  }

  function renderQuizStep(stepIndex) {
    if (stepIndex < 0 || stepIndex >= quizData.length) return;
    currentQuizStep = stepIndex;
    
    const q = quizData[currentQuizStep];
    
    // Update progress
    quizStepLabel.textContent = `Question ${currentQuizStep + 1} of ${quizData.length}`;
    quizProgressBar.style.width = `${((currentQuizStep) / quizData.length) * 100}%`;
    
    // Update question
    quizQuestionText.textContent = q.question;
    
    // Render options
    quizOptions.innerHTML = '';
    q.options.forEach(opt => {
      const div = document.createElement("div");
      div.className = "quiz-option" + (quizAnswers[q.id] === opt.value ? " selected" : "");
      div.innerHTML = `<span class="opt-icon">${opt.icon}</span><span class="opt-label">${opt.label}</span>`;
      
      div.onclick = () => {
        document.querySelectorAll(".quiz-option").forEach(el => el.classList.remove("selected"));
        div.classList.add("selected");
        quizAnswers[q.id] = opt.value;
        quizNextBtn.disabled = false;
        
        // Auto-advance after small delay for smooth UX
        setTimeout(() => handleQuizNext(), 400);
      };
      
      quizOptions.appendChild(div);
    });
    
    // Button states
    quizPrevBtn.disabled = currentQuizStep === 0;
    quizNextBtn.disabled = !quizAnswers[q.id];
    quizNextBtn.textContent = currentQuizStep === quizData.length - 1 ? "Get Results ✨" : "Next →";
  }

  function handleQuizNext() {
    if (!quizAnswers[quizData[currentQuizStep].id]) return;
    
    if (currentQuizStep === quizData.length - 1) {
      submitQuiz();
    } else {
      renderQuizStep(currentQuizStep + 1);
    }
  }

  function submitQuiz() {
    quizActive.classList.add("hidden");
    quizResults.classList.remove("hidden");
    
    // Fake loading state
    quizProgressBar.style.width = "100%";
    document.getElementById("quizResultMessage").textContent = "Analyzing your readiness...";
    document.getElementById("quizActionsList").innerHTML = "";
    document.getElementById("quizAiTip").classList.add("hidden");
    document.getElementById("quizRingFill").style.strokeDashoffset = "326.7"; // 0%
    document.getElementById("quizScoreText").textContent = "0%";

    fetch("/api/quiz-result", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ answers: quizAnswers })
    })
    .then(res => res.json())
    .then(data => renderQuizResults(data))
    .catch(err => {
      console.error(err);
      document.getElementById("quizResultMessage").textContent = "Error analyzing results. Try again.";
    });
  }

  function renderQuizResults(data) {
    // Animate score ring (circumference is approx 326.7)
    const offset = 326.7 - (326.7 * data.readiness) / 100;
    setTimeout(() => {
      document.getElementById("quizRingFill").style.strokeDashoffset = offset;
      
      // Animate number counter
      let count = 0;
      const interval = setInterval(() => {
        count += 2;
        if (count >= data.readiness) {
          count = data.readiness;
          clearInterval(interval);
        }
        document.getElementById("quizScoreText").textContent = count + "%";
      }, 20);
    }, 100);

    document.getElementById("quizResultMessage").textContent = data.message;

    // Render actions
    const actionsList = document.getElementById("quizActionsList");
    actionsList.innerHTML = '';
    
    if (data.actions && data.actions.length > 0) {
      data.actions.forEach(action => {
        const div = document.createElement("div");
        div.className = `action-item priority-${action.priority}`;
        div.innerHTML = `
          <div class="action-icon">${action.icon}</div>
          <div class="action-content">
            <h4>${action.title}</h4>
            <p>${action.desc}</p>
          </div>
        `;
        actionsList.appendChild(div);
      });
    } else {
      actionsList.innerHTML = `<div class="action-item"><div class="action-icon">🌟</div><div class="action-content"><h4>All Set!</h4><p>You have zero pending actions. Don't forget to vote on polling day!</p></div></div>`;
    }

    // AI Tip
    if (data.ai_tip) {
      const tipEl = document.getElementById("quizAiTip");
      tipEl.innerHTML = `<strong>💡 ElectoGuide Tip:</strong> ${formatText(data.ai_tip)}`;
      tipEl.classList.remove("hidden");
    }
  }

  // Add subtle particle effect to hero
  function createParticles() {
    const container = document.getElementById('heroParticles');
    if (!container) return;
    
    for (let i = 0; i < 20; i++) {
      const p = document.createElement('div');
      p.style.position = 'absolute';
      p.style.width = Math.random() * 4 + 2 + 'px';
      p.style.height = p.style.width;
      p.style.background = 'rgba(232, 184, 75, 0.4)'; // gold
      p.style.borderRadius = '50%';
      p.style.left = Math.random() * 100 + '%';
      p.style.top = Math.random() * 100 + '%';
      p.style.animation = `floatStar ${Math.random() * 10 + 10}s linear infinite`;
      p.style.animationDelay = `-${Math.random() * 10}s`;
      container.appendChild(p);
    }
  }
  createParticles();

})();

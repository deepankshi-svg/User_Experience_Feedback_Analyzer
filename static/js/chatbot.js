/* UX Assistant Chatbot (floating widget + full-page mode) */

(function () {
  const STORAGE_KEY = "ux_assistant_session_history";
  const WELCOME_MESSAGE =
    "Hi! I'm **UX Assistant**, connected to your live feedback database in **Local Feedback Analytics** mode. " +
    "Ask me to explain emotions, probability scores, summarize feedback, identify UX complaints, or suggest improvements.";
  const INITIAL_SUGGESTIONS = [
    "Which emotion is most common?",
    "Why are users unhappy?",
    "Summarize my analyzed feedback",
    "Suggest UX improvements",
    "Show dashboard statistics",
  ];

  let activeContextAnalysis = null;
  let chatHistory = loadHistory();

  function loadHistory() {
    try {
      const raw = sessionStorage.getItem(STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      if (Array.isArray(parsed) && parsed.length > 0) return parsed;
    } catch (e) {}
    return [
      {
        role: "assistant",
        text: WELCOME_MESSAGE,
        time: formatTime(new Date()),
        suggestions: INITIAL_SUGGESTIONS,
      },
    ];
  }

  function saveHistory() {
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(chatHistory.slice(-40)));
    } catch (e) {}
  }

  function formatTime(date) {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  }

  // Safe lightweight markdown renderer (escapes HTML first!)
  function renderMarkdown(text) {
    const escaped = escapeHtml(text || "");
    const lines = escaped.split(/\r?\n/);
    let html = "";
    let inList = false;

    const formatInline = (line) =>
      line
        .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
        .replace(/\*(.+?)\*/g, "<em>$1</em>")
        .replace(/`([^`]+)`/g, "<code>$1</code>");

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) {
        if (inList) {
          html += "</ul>";
          inList = false;
        }
        continue;
      }
      if (line.startsWith("- ") || line.startsWith("• ")) {
        if (!inList) {
          html += "<ul>";
          inList = true;
        }
        html += `<li>${formatInline(line.slice(2))}</li>`;
      } else {
        if (inList) {
          html += "</ul>";
          inList = false;
        }
        html += `<p>${formatInline(line)}</p>`;
      }
    }
    if (inList) html += "</ul>";
    return html || `<p>${escaped}</p>`;
  }

  function mountChatInstance(config) {
    const messagesEl = document.getElementById(config.messagesId);
    const suggestionsEl = document.getElementById(config.suggestionsId);
    const formEl = document.getElementById(config.formId);
    const inputEl = document.getElementById(config.inputId);
    const sendBtn = document.getElementById(config.sendBtnId);
    const clearBtn = document.getElementById(config.clearBtnId);

    if (!messagesEl || !formEl || !inputEl) return null;

    function renderMessages() {
      messagesEl.innerHTML = chatHistory
        .map(
          (msg) => `
            <div class="chat-bubble-row ${msg.role}">
              <div class="chat-bubble">${msg.role === "assistant" ? renderMarkdown(msg.text) : escapeHtml(msg.text)}</div>
              <span class="chat-time">${escapeHtml(msg.time || "")}</span>
            </div>
          `
        )
        .join("");
      messagesEl.scrollTop = messagesEl.scrollHeight;

      if (suggestionsEl) {
        const lastAssistant = [...chatHistory].reverse().find((m) => m.role === "assistant");
        const chips = lastAssistant?.suggestions || INITIAL_SUGGESTIONS;
        suggestionsEl.innerHTML = chips
          .slice(0, 4)
          .map((q) => `<button type="button" class="chat-chip" data-q="${escapeHtml(q)}">${escapeHtml(q)}</button>`)
          .join("");
        suggestionsEl.querySelectorAll(".chat-chip").forEach((chip) => {
          chip.addEventListener("click", () => sendMessage(chip.dataset.q));
        });
      }
    }

    function showTyping() {
      const el = document.createElement("div");
      el.className = "chat-bubble-row assistant";
      el.id = `${config.messagesId}_typing`;
      el.innerHTML = `<div class="chat-typing" aria-label="UX Assistant is typing"><span></span><span></span><span></span></div>`;
      messagesEl.appendChild(el);
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    function hideTyping() {
      document.getElementById(`${config.messagesId}_typing`)?.remove();
    }

    async function sendMessage(text) {
      const message = String(text ?? inputEl.value).trim();
      if (!message) return;

      inputEl.value = "";
      if (sendBtn) sendBtn.disabled = true;

      chatHistory.push({
        role: "user",
        text: message,
        time: formatTime(new Date()),
      });
      saveHistory();
      renderMessages();
      showTyping();

      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message,
            context_analysis: activeContextAnalysis,
          }),
        });
        const data = await res.json();
        hideTyping();

        if (!res.ok) {
          throw new Error(data.error || "Unable to get response.");
        }

        chatHistory.push({
          role: "assistant",
          text: data.reply || "No response generated.",
          time: formatTime(new Date()),
          suggestions: data.suggestions || INITIAL_SUGGESTIONS,
        });
        saveHistory();
        renderMessages();
      } catch (err) {
        hideTyping();
        chatHistory.push({
          role: "assistant",
          text: `Sorry, I couldn't process that right now: ${err.message}`,
          time: formatTime(new Date()),
          suggestions: INITIAL_SUGGESTIONS,
        });
        saveHistory();
        renderMessages();
      } finally {
        if (sendBtn) sendBtn.disabled = false;
        inputEl.focus();
      }
    }

    function clearChat() {
      chatHistory = [
        {
          role: "assistant",
          text: "Chat cleared. I'm ready to help with your analyzed feedback, emotion trends, and UX suggestions!",
          time: formatTime(new Date()),
          suggestions: INITIAL_SUGGESTIONS,
        },
      ];
      saveHistory();
      renderMessages();
    }

    formEl.addEventListener("submit", (e) => {
      e.preventDefault();
      sendMessage();
    });

    clearBtn?.addEventListener("click", clearChat);

    renderMessages();
    return { sendMessage, renderMessages, clearChat };
  }

  document.addEventListener("DOMContentLoaded", () => {
    // Mount floating widget (all pages except /assistant)
    const fab = document.getElementById("chatFab");
    const widget = document.getElementById("chatWidget");
    const closeBtn = document.getElementById("chatCloseBtn");

    const floating = mountChatInstance({
      messagesId: "chatMessages",
      suggestionsId: "chatSuggestions",
      formId: "chatForm",
      inputId: "chatInput",
      sendBtnId: "chatSendBtn",
      clearBtnId: "chatClearBtn",
    });

    // Mount full-page assistant (/assistant)
    const fullPage = mountChatInstance({
      messagesId: "pageChatMessages",
      suggestionsId: "pageChatSuggestions",
      formId: "pageChatForm",
      inputId: "pageChatInput",
      sendBtnId: "pageChatSendBtn",
      clearBtnId: "pageChatClearBtn",
    });

    // Wire prompt cards on full-page /assistant
    document.querySelectorAll("[data-assistant-prompt]").forEach((btn) => {
      btn.addEventListener("click", () => {
        fullPage?.sendMessage(btn.dataset.assistantPrompt);
      });
    });

    function openWidget() {
      if (!widget) return;
      widget.classList.add("open");
      floating?.renderMessages();
      setTimeout(() => document.getElementById("chatInput")?.focus(), 120);
    }

    function closeWidget() {
      widget?.classList.remove("open");
    }

    fab?.addEventListener("click", () => {
      if (widget?.classList.contains("open")) closeWidget();
      else openWidget();
    });
    closeBtn?.addEventListener("click", closeWidget);

    // Public helper so Analyze page can pass the latest analysis context & ask a question
    window.UXAssistant = {
      setAnalysisContext(analysis) {
        activeContextAnalysis = analysis || null;
      },
      ask(question) {
        if (floating && widget) {
          openWidget();
          floating.sendMessage(question);
        } else if (fullPage) {
          fullPage.sendMessage(question);
        }
      },
    };
  });
})();

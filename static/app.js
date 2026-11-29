const chatContainer = document.getElementById("chatContainer");
const welcomeScreen = document.getElementById("welcomeScreen");
const messagesList = document.getElementById("messagesList");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const sendBtn = document.getElementById("sendBtn");
const imageInput = document.getElementById("imageInput");
const imagePreviewBar = document.getElementById("imagePreviewBar");
const imagePreviewThumb = document.getElementById("imagePreviewThumb");
const imagePreviewName = document.getElementById("imagePreviewName");
const removeImageBtn = document.getElementById("removeImageBtn");
const newChatBtn = document.getElementById("newChatBtn");
const historyList = document.getElementById("historyList");
const docUploadInput = document.getElementById("docUploadInput");
const apiStatusPill = document.getElementById("apiStatusPill");
const modelBadge = document.getElementById("modelBadge");
const toggleSidebarBtn = document.getElementById("toggleSidebarBtn");
const sidebar = document.getElementById("sidebar");
const catalogModal = document.getElementById("catalogModal");
const openCatalogBtn = document.getElementById("openCatalogBtn");
const closeCatalogBtn = document.getElementById("closeCatalogBtn");
const catalogBody = document.getElementById("catalogBody");

let sessions = JSON.parse(localStorage.getItem("pustaka_sessions") || "[]");
let activeSessionId = null;
let selectedImageFile = null;

function saveSessions() {
  localStorage.setItem("pustaka_sessions", JSON.stringify(sessions.slice(0, 20)));
}

function getActiveSession() {
  return sessions.find((s) => s.id === activeSessionId) || null;
}

function createNewSession() {
  const id = "chat_" + Date.now();
  const session = { id, title: "Percakapan Baru", messages: [] };
  sessions.unshift(session);
  activeSessionId = id;
  saveSessions();
  renderHistory();
  renderMessages();
}

let openMenuSessionId = null;

document.addEventListener("click", () => {
  if (openMenuSessionId !== null) {
    openMenuSessionId = null;
    renderHistory();
  }
});

function renderHistory() {
  historyList.innerHTML = "";
  const ordered = [...sessions].sort((a, b) => (b.pinned ? 1 : 0) - (a.pinned ? 1 : 0));

  ordered.forEach((s) => {
    const row = document.createElement("div");
    row.className = "history-item" + (s.id === activeSessionId ? " active" : "");

    const titleSpan = document.createElement("span");
    titleSpan.className = "history-title";
    titleSpan.textContent = s.title;
    if (s.pinned) {
      titleSpan.innerHTML = `<svg class="ui-icon" style="width:12px;height:12px;vertical-align:-2px;margin-right:5px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/></svg>${escapeHtml(s.title)}`;
    }
    row.appendChild(titleSpan);

    const menuBtn = document.createElement("button");
    menuBtn.type = "button";
    menuBtn.className = "history-menu-btn";
    menuBtn.title = "Opsi chat";
    menuBtn.textContent = "⋮";
    menuBtn.onclick = (e) => {
      e.stopPropagation();
      openMenuSessionId = openMenuSessionId === s.id ? null : s.id;
      renderHistory();
    };
    row.appendChild(menuBtn);

    if (openMenuSessionId === s.id) {
      const dropdown = document.createElement("div");
      dropdown.className = "history-dropdown";
      dropdown.onclick = (e) => e.stopPropagation();

      const pinBtn = document.createElement("button");
      pinBtn.type = "button";
      pinBtn.className = "history-dropdown-item";
      pinBtn.innerHTML = `<svg class="ui-icon" style="width:14px;height:14px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/></svg><span>${s.pinned ? "Unpin" : "Pin"}</span>`;
      pinBtn.onclick = () => {
        s.pinned = !s.pinned;
        openMenuSessionId = null;
        saveSessions();
        renderHistory();
      };

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "history-dropdown-item danger";
      delBtn.innerHTML = `<svg class="ui-icon" style="width:14px;height:14px;color:currentColor;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/></svg><span>Delete</span>`;
      delBtn.onclick = () => {
        sessions = sessions.filter((item) => item.id !== s.id);
        openMenuSessionId = null;
        if (sessions.length === 0) {
          createNewSession();
        } else {
          if (activeSessionId === s.id) {
            activeSessionId = sessions[0].id;
          }
          saveSessions();
          renderHistory();
          renderMessages();
        }
      };

      dropdown.appendChild(pinBtn);
      dropdown.appendChild(delBtn);
      row.appendChild(dropdown);
    }

    row.onclick = () => {
      openMenuSessionId = null;
      activeSessionId = s.id;
      renderHistory();
      renderMessages();
      sidebar.classList.remove("open");
    };
    historyList.appendChild(row);
  });
}

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function formatInlineMarkdown(escapedLine) {
  let html = escapedLine;
  html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/\*([^*]+?)\*/g, "<em>$1</em>");
  return html;
}

function splitTableRow(line) {
  let trimmed = line.trim();
  if (trimmed.startsWith("|")) trimmed = trimmed.slice(1);
  if (trimmed.endsWith("|")) trimmed = trimmed.slice(0, -1);
  return trimmed.split("|").map((cell) => formatInlineMarkdown(cell.trim()));
}

function isTableSeparator(line) {
  const trimmed = line.trim();
  if (!trimmed.includes("|") && !trimmed.includes("-")) return false;
  let core = trimmed;
  if (core.startsWith("|")) core = core.slice(1);
  if (core.endsWith("|")) core = core.slice(0, -1);
  const parts = core.split("|");
  return parts.length >= 2 && parts.every((p) => /^\s*:?-{3,}:?\s*$/.test(p));
}

function formatMarkdown(text) {
  const lines = escapeHtml(text).split(/\r?\n/);
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];

    // Markdown table
    if (
      line.includes("|") &&
      i + 1 < lines.length &&
      isTableSeparator(lines[i + 1])
    ) {
      const headers = splitTableRow(line);
      i += 2;
      const bodyRows = [];
      while (i < lines.length && lines[i].trim() && lines[i].includes("|")) {
        bodyRows.push(splitTableRow(lines[i]));
        i += 1;
      }
      const thead = `<thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead>`;
      const tbody = `<tbody>${bodyRows
        .map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`)
        .join("")}</tbody>`;
      blocks.push(`<table class="md-table">${thead}${tbody}</table>`);
      continue;
    }

    // Headings (#, ##, ###)
    const headingMatch = line.match(/^\s*#{1,3}\s+(.+)$/);
    if (headingMatch) {
      blocks.push(`<div class="md-heading">${formatInlineMarkdown(headingMatch[1])}</div>`);
      i += 1;
      continue;
    }

    // Unordered list (- or *)
    if (/^\s*[-*]\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*[-*]\s+/.test(lines[i])) {
        const itemText = lines[i].replace(/^\s*[-*]\s+/, "");
        items.push(`<li>${formatInlineMarkdown(itemText)}</li>`);
        i += 1;
      }
      blocks.push(`<ul>${items.join("")}</ul>`);
      continue;
    }

    // Ordered list (1., 2., ...)
    if (/^\s*\d+\.\s+/.test(line)) {
      const items = [];
      while (i < lines.length && /^\s*\d+\.\s+/.test(lines[i])) {
        const itemText = lines[i].replace(/^\s*\d+\.\s+/, "");
        items.push(`<li>${formatInlineMarkdown(itemText)}</li>`);
        i += 1;
      }
      blocks.push(`<ol>${items.join("")}</ol>`);
      continue;
    }

    // Empty line
    if (!line.trim()) {
      blocks.push("<br/>");
      i += 1;
      continue;
    }

    // Regular paragraph line
    const paraLines = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].match(/^\s*#{1,3}\s+/) &&
      !/^\s*[-*]\s+/.test(lines[i]) &&
      !/^\s*\d+\.\s+/.test(lines[i]) &&
      !(lines[i].includes("|") && i + 1 < lines.length && isTableSeparator(lines[i + 1]))
    ) {
      paraLines.push(formatInlineMarkdown(lines[i]));
      i += 1;
    }
    blocks.push(`<p class="md-p">${paraLines.join("<br/>")}</p>`);
  }

  return blocks.join("").replace(/(?:<br\/>)+$/g, "").replace(/^(?:<br\/>)+/g, "");
}

function renderMessages() {
  const session = getActiveSession();
  messagesList.innerHTML = "";
  if (!session || session.messages.length === 0) {
    welcomeScreen.hidden = false;
    return;
  }
  welcomeScreen.hidden = true;

  session.messages.forEach((m) => {
    const row = document.createElement("div");
    row.className = `msg-row ${m.role}`;

    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";

    if (m.imageUrl) {
      const img = document.createElement("img");
      img.src = m.imageUrl;
      img.className = "msg-img";
      bubble.appendChild(img);
    }

    const content = document.createElement("div");
    content.innerHTML = m.role === "assistant" ? formatMarkdown(m.text) : escapeHtml(m.text).replace(/\n/g, "<br/>");
    bubble.appendChild(content);
    row.appendChild(bubble);

    messagesList.appendChild(row);
  });

  chatContainer.scrollTop = chatContainer.scrollHeight;
}

function formatModelLabel(rawModel) {
  if (!rawModel) return "PustakaAI";
  const m = rawModel.toLowerCase();
  if (m.includes("gpt-oss-120b")) return "Groq • GPT-OSS 120B";
  if (m.includes("gpt-oss-20b")) return "Groq • GPT-OSS 20B";
  if (m.includes("qwen3.8-27b")) return "Groq • Qwen 3.8 27B";
  if (m.startsWith("groq/")) return "Groq • " + rawModel.split("/").pop();
  return rawModel;
}

async function refreshHealthAndMetrics() {
  try {
    const [hRes, mRes] = await Promise.all([fetch("/api/health"), fetch("/api/metrics")]);
    const health = await hRes.json();
    const metrics = await mRes.json();

    modelBadge.textContent = `${formatModelLabel(health.model)} • ${health.rag_chunks} RAG`;
    modelBadge.title = health.model;
    if (!health.api_key_configured) {
      apiStatusPill.textContent = "Isi GEMINI_API_KEY di .env";
      apiStatusPill.title = "";
      apiStatusPill.className = "status-pill warn";
    } else if (health.api_reachable === false) {
      apiStatusPill.textContent = "API Bermasalah";
      apiStatusPill.title = health.api_status_detail || "Gagal menghubungi layanan Gemini API";
      apiStatusPill.className = "status-pill warn";
    } else {
      apiStatusPill.textContent = "API Terhubung";
      apiStatusPill.title = health.api_status_detail || "";
      apiStatusPill.className = "status-pill ok";
    }

    document.getElementById("mCalls").textContent = metrics.total_calls;
    document.getElementById("mTokens").textContent = metrics.total_tokens;
    document.getElementById("mCost").textContent = `Rp ${metrics.total_cost_idr}`;
  } catch {
    apiStatusPill.textContent = "Server Offline";
    apiStatusPill.className = "status-pill warn";
  }
}

async function sendMessage(text) {
  if (!text.trim() && !selectedImageFile) return;
  if (!getActiveSession()) createNewSession();

  const session = getActiveSession();
  if (session.messages.length === 0) {
    session.title = text.slice(0, 34) + (text.length > 34 ? "..." : "");
  }

  let imageUrl = null;
  if (selectedImageFile) {
    imageUrl = URL.createObjectURL(selectedImageFile);
  }

  const historyPayload = session.messages.map((m) => ({ role: m.role, text: m.text }));
  session.messages.push({ role: "user", text, imageUrl });
  renderHistory();
  renderMessages();

  const formData = new FormData();
  formData.append("message", text || "Identifikasi buku pada gambar ini dan cek ketersediaannya.");
  formData.append("history", JSON.stringify(historyPayload));
  if (selectedImageFile) {
    formData.append("image", selectedImageFile);
  }

  messageInput.value = "";
  messageInput.style.height = "auto";
  selectedImageFile = null;
  imageInput.value = "";
  imagePreviewBar.hidden = true;

  sendBtn.disabled = true;
  const typingRow = document.createElement("div");
  typingRow.className = "msg-row assistant";
  typingRow.innerHTML = `<div class="msg-bubble">⏳ PustakaAI sedang memproses...</div>`;
  messagesList.appendChild(typingRow);
  chatContainer.scrollTop = chatContainer.scrollHeight;

  try {
    const res = await fetch("/api/chat", { method: "POST", body: formData });
    const data = await res.json();
    typingRow.remove();
    session.messages.push({ role: "assistant", text: data.reply, meta: data });
    saveSessions();
    renderMessages();
    refreshHealthAndMetrics();
  } catch (err) {
    typingRow.remove();
    session.messages.push({ role: "assistant", text: "⚠️ Gagal menghubungi server lokal." });
    renderMessages();
  } finally {
    sendBtn.disabled = false;
  }
}

chatForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sendMessage(messageInput.value);
});

messageInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    sendMessage(messageInput.value);
  }
});

messageInput.addEventListener("input", () => {
  messageInput.style.height = "auto";
  messageInput.style.height = messageInput.scrollHeight + "px";
});

document.querySelectorAll(".starter-card").forEach((btn) => {
  btn.addEventListener("click", () => sendMessage(btn.dataset.prompt));
});

imageInput.addEventListener("change", () => {
  const file = imageInput.files[0];
  if (!file) return;
  selectedImageFile = file;
  imagePreviewThumb.src = URL.createObjectURL(file);
  imagePreviewName.textContent = file.name;
  imagePreviewBar.hidden = false;
});

removeImageBtn.addEventListener("click", () => {
  selectedImageFile = null;
  imageInput.value = "";
  imagePreviewBar.hidden = true;
});

docUploadInput.addEventListener("change", async () => {
  const file = docUploadInput.files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch("/api/upload-doc", { method: "POST", body: fd });
  const data = await res.json();
  if (res.ok) {
    alert(`Dokumen "${data.filename}" berhasil ditambahkan (+${data.chunks_added} chunk RAG).`);
    refreshHealthAndMetrics();
  } else {
    alert(data.detail || "Gagal mengunggah dokumen.");
  }
  docUploadInput.value = "";
});

newChatBtn.addEventListener("click", createNewSession);

toggleSidebarBtn.addEventListener("click", () => sidebar.classList.toggle("open"));

openCatalogBtn.addEventListener("click", async () => {
  catalogModal.hidden = false;
  const res = await fetch("/api/catalog");
  const data = await res.json();
  const rows = data.books
    .map(
      (b) => `
      <tr>
        <td><code>${b.id}</code></td>
        <td><strong>${b.judul}</strong><br/><small>${b.penulis} (${b.tahun})</small></td>
        <td>${b.lokasi_rak}</td>
        <td>${b.tersedia}/${b.total_eksemplar}</td>
        <td>${b.status}</td>
      </tr>`
    )
    .join("");
  catalogBody.innerHTML = `
    <table class="catalog-table">
      <thead><tr><th>ID</th><th>Judul &amp; Penulis</th><th>Rak</th><th>Stok</th><th>Status</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
});

closeCatalogBtn.addEventListener("click", () => (catalogModal.hidden = true));
catalogModal.addEventListener("click", (e) => {
  if (e.target === catalogModal) catalogModal.hidden = true;
});

if (sessions.length === 0) createNewSession();
else {
  activeSessionId = sessions[0].id;
  renderHistory();
  renderMessages();
}
refreshHealthAndMetrics();

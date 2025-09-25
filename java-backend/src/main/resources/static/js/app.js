// ===== 配置 =====
const STORE_KEY = "algo_conversations_v1";
const CHAT_API = "/api/ask"; // 若后端路径不同，改这里

const $ = (id) => document.getElementById(id);

// ===== 状态（localStorage 持久化）=====
let state = {
  currentId: null,
  items: {
    // [id]: { name: "对话 N", messages: [{role:"user"/"assistant", text:"...", raw?:object}] }
  },
};

function save() {
  localStorage.setItem(STORE_KEY, JSON.stringify(state));
}
function load() {
  try {
    const raw = localStorage.getItem(STORE_KEY);
    if (raw) state = JSON.parse(raw);
  } catch {}
  if (!state.currentId || !state.items[state.currentId]) addConversation();
  else renderAll();
}

function uuid() {
  if (crypto?.randomUUID) return crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, function (c) {
    const r = (Math.random() * 16) | 0;
    const v = c === "x" ? r : (r & 0x3) | 0x8;
    return v.toString(16);
  });
}

function addConversation() {
  const id = uuid();
  const idx = Object.keys(state.items).length + 1;
  state.items[id] = { name: `对话 ${idx}`, messages: [] };
  state.currentId = id;
  save();
  renderAll();
}

function switchConversation(id) {
  if (!state.items[id]) return;
  state.currentId = id;
  save();
  renderAll();
}

function renderHistory() {
  const ul = $("history");
  ul.innerHTML = "";
  Object.entries(state.items).forEach(([id, conv]) => {
    const li = document.createElement("li");
    li.className = "w-full";
    const a = document.createElement("a");
    a.className = "whitespace-nowrap overflow-hidden text-ellipsis " + (id === state.currentId ? "active" : "");
    a.textContent = conv.name;
    a.href = "javascript:void(0)";
    a.onclick = () => switchConversation(id);
    li.appendChild(a);
    ul.appendChild(li);
  });
}

function renderChat() {
  const box = $("chat");
  box.innerHTML = "";
  const conv = state.items[state.currentId] || { messages: [] };

  conv.messages.forEach((m) => {
    if (m.role === "user") {
      const wrap = document.createElement("div");
      wrap.className = "chat chat-end";
      wrap.innerHTML = `<div class="chat-bubble chat-bubble-primary">${escapeHtml(m.text || "")}</div>`;
      box.appendChild(wrap);
    } else {
      const wrap = document.createElement("div");
      wrap.className = "chat chat-start";
      wrap.innerHTML = `<div class="chat-bubble bg-base-200 text-base-content">${escapeHtml(m.text || "")}</div>`;
      box.appendChild(wrap);

      if (m.raw) {
        const card = document.createElement("div");
        card.className = "bg-base-200 rounded-xl p-3";
        const pre = document.createElement("pre");
        const code = document.createElement("code");
        code.className = "language-json";
        code.textContent = JSON.stringify(m.raw, null, 2);
        pre.appendChild(code);
        card.appendChild(pre);
        box.appendChild(card);
      }
    }
  });

  // 滚到底 + 高亮
  box.scrollTop = box.scrollHeight;
  if (window.hljs) hljs.highlightAll();
}

function renderAll() {
  renderHistory();
  renderChat();
}

function escapeHtml(s) {
  return String(s || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
}

// ===== 发送 =====
async function send() {
  const text = $("question-input").value.trim();
  if (!text) return;

  const conv = state.items[state.currentId];
  if (!conv) return;

  // 先渲染用户消息
  conv.messages.push({ role: "user", text });
  $("question-input").value = "";
  renderChat();
  save();

  const body = {
    conversation_id: state.currentId,
    question: text,
    constraints: "", // 新 UI 不再输入 constraints
    preferred_answer_style: "concise",
    need_reasoning_steps: false,
    domain: "algorithms",
    lang: $("lang").value,
    reset: false,
    extra: { temperature: 0.2, top_p: 1.0, model: $("model").value },
  };

  try {
    const res = await fetch(CHAT_API, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    // 非 2xx 也尝试读取 body 以便展示
    let json = null;
    const textBody = await res.text();
    try { json = JSON.parse(textBody); } catch { json = { error: textBody || res.statusText }; }

    let summary = "";
    if (json && json.answer) {
      const a = json.answer;
      summary = a.final || a.final_ || "[无 final 字段，见原始 JSON]";
    } else {
      summary = "[无结构化字段，见原始 JSON]";
    }

    conv.messages.push({ role: "assistant", text: summary, raw: json });
    save();
    renderChat();
  } catch (e) {
    conv.messages.push({ role: "assistant", text: `请求失败：${e}` });
    save();
    renderChat();
  }
}

// ===== 事件绑定 =====
$("add-chat").addEventListener("click", addConversation);
$("send-btn").addEventListener("click", send);
$("question-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
    e.preventDefault();
    send();
  }
});

// ===== 启动 =====
load();

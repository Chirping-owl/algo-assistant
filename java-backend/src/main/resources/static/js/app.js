// ===== 配置 =====
const STORE_KEY = "algo_conversations_v1";
const CHAT_API = "/api/ask"; // 若后端路径不同，改这里
const FILES_API = "/api/files"; // 文件上传接口

const $ = (id) => document.getElementById(id);

// ===== 状态（localStorage 持久化）=====
let state = {
  currentId: null,
  items: {
    // [id]: { name: "对话 N", messages: [{role:"user"/"assistant", text:"...", raw?:object}] }
  },
};

// ===== 新增：工具条选项状态 =====
let options = {
  enableRag: false,
  ragMode: 'chunks',
  enableWebSearch: false,
  tools: [],
};

// ===== 新增：已上传文件状态 =====
let sessionFiles = [
  // { id: 'session_file_id', name: 'filename.pdf', path: '/path/to/file' }
];

function save() {
  localStorage.setItem(STORE_KEY, JSON.stringify(state));
  localStorage.setItem(STORE_KEY + '_options', JSON.stringify(options));
  localStorage.setItem(STORE_KEY + '_files', JSON.stringify(sessionFiles));
}

function load() {
  try {
    const raw = localStorage.getItem(STORE_KEY);
    if (raw) state = JSON.parse(raw);

    const optionsRaw = localStorage.getItem(STORE_KEY + '_options');
    if (optionsRaw) options = JSON.parse(optionsRaw);

    const filesRaw = localStorage.getItem(STORE_KEY + '_files');
    if (filesRaw) sessionFiles = JSON.parse(filesRaw);
  } catch {}

  if (!state.currentId || !state.items[state.currentId]) addConversation();
  else renderAll();

  // 恢复工具条状态
  restoreOptionsUI();
  renderUploadedFiles();
}

function restoreOptionsUI() {
  $('toggle-rag').checked = options.enableRag;
  $('rag-mode').value = options.ragMode;
  $('toggle-websearch').checked = options.enableWebSearch;
  $('tool-weather').checked = options.tools.includes('weather');
  $('tool-wait').checked = options.tools.includes('wait');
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

// ===== 新增：删除对话 =====
function deleteConversation(id) {
  if (!confirm('确定要删除这个对话吗？')) return;

  delete state.items[id];

  // 如果删除的是当前对话，切换到其他对话或新建
  if (state.currentId === id) {
    const remainingIds = Object.keys(state.items);
    if (remainingIds.length > 0) {
      state.currentId = remainingIds[0];
    } else {
      addConversation();
      return;
    }
  }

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
    a.className = "flex items-center justify-between whitespace-nowrap overflow-hidden text-ellipsis pr-2 " +
        (id === state.currentId ? "active" : "");

    const span = document.createElement("span");
    span.textContent = conv.name;
    span.className = "flex-1 overflow-hidden text-ellipsis";

    const deleteBtn = document.createElement("button");
    deleteBtn.className = "btn btn-ghost btn-xs text-error hover:bg-error hover:text-white";
    deleteBtn.innerHTML = "×";
    deleteBtn.onclick = (e) => {
      e.stopPropagation();
      deleteConversation(id);
    };

    a.appendChild(span);
    a.appendChild(deleteBtn);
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
        card.className = "bg-base-200 rounded-xl p-3 mt-2";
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

// ===== 新增：渲染已上传文件 =====
function renderUploadedFiles() {
  const container = $('uploaded-files');
  container.innerHTML = '';

  sessionFiles.forEach(file => {
    const badge = document.createElement('div');
    badge.className = 'badge badge-outline badge-sm gap-1';
    badge.innerHTML = `
      <span>${file.name}</span>
      <button class="btn btn-ghost btn-xs text-error" onclick="removeFile('${file.id}')">×</button>
    `;
    container.appendChild(badge);
  });
}

function removeFile(fileId) {
  sessionFiles = sessionFiles.filter(f => f.id !== fileId);
  save();
  renderUploadedFiles();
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

// ===== 新增：文件上传 =====
async function uploadFiles() {
  const fileInput = $('file-upload');
  const files = fileInput.files;

  if (files.length === 0) {
    alert('请选择要上传的文件');
    return;
  }

  const formData = new FormData();
  for (let file of files) {
    formData.append('files', file);
  }

  try {
    const res = await fetch(FILES_API, {
      method: 'POST',
      body: formData
    });

    const result = await res.json();

    if (res.ok && result.files) {
      // 添加到已上传文件列表
      result.files.forEach(file => {
        sessionFiles.push({
          id: file.session_file_id,
          name: file.filename,
          path: file.path
        });
      });

      fileInput.value = ''; // 清空文件输入
      save();
      renderUploadedFiles();
      alert(`成功上传 ${result.files.length} 个文件`);
    } else {
      alert('上传失败：' + (result.error || '未知错误'));
    }
  } catch (e) {
    alert('上传失败：' + e.message);
  }
}

// ===== 发送（更新：加入新参数）=====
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

  // ===== 新增：构建完整请求体 =====
  const body = {
    conversation_id: state.currentId,
    question: text,
    constraints: "", // 新 UI 不再输入 constraints
    preferred_answer_style: "concise",
    need_reasoning_steps: false,
    domain: "algorithms",
    lang: $("lang").value,
    reset: false,
    extra: {
      temperature: 0.2,
      top_p: 1.0,
      model: $("model").value
    },
    // 新增的参数
    enable_rag: options.enableRag,
    rag_mode: options.ragMode,
    enable_web_search: options.enableWebSearch,
    tools: options.tools,
    session_file_ids: sessionFiles.map(f => f.id)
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

// ===== 新增：工具条事件绑定 =====
$('toggle-rag').addEventListener('change', (e) => {
  options.enableRag = e.target.checked;
  save();
});

$('rag-mode').addEventListener('change', (e) => {
  options.ragMode = e.target.value;
  save();
});

$('toggle-websearch').addEventListener('change', (e) => {
  options.enableWebSearch = e.target.checked;
  save();
});

$('tool-weather').addEventListener('change', (e) => {
  if (e.target.checked) {
    if (!options.tools.includes('weather')) {
      options.tools.push('weather');
    }
  } else {
    options.tools = options.tools.filter(t => t !== 'weather');
  }
  save();
});

$('tool-wait').addEventListener('change', (e) => {
  if (e.target.checked) {
    if (!options.tools.includes('wait')) {
      options.tools.push('wait');
    }
  } else {
    options.tools = options.tools.filter(t => t !== 'wait');
  }
  save();
});

$('upload-btn').addEventListener('click', uploadFiles);

// ===== RAG 控制按钮事件 =====
$('btn-rag-refresh').addEventListener('click', async () => {
  // 这里可以调用刷新知识库的API
  alert('刷新知识库功能待实现');
});

$('btn-rag-addpdf').addEventListener('click', () => {
  // 触发文件选择
  $('file-upload').click();
});

// ===== 启动 =====
load();

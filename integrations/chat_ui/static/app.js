const STORAGE_KEY = "k8s-agent-chat.sessions";
const AGENT_URL_KEY = "k8s-agent-chat.agentUrl";
const DEFAULT_AGENT_URL = "http://localhost:8010";

const chatList = document.querySelector("#chatList");
const chatTitle = document.querySelector("#chatTitle");
const threadId = document.querySelector("#threadId");
const messages = document.querySelector("#messages");
const form = document.querySelector("#chatForm");
const promptInput = document.querySelector("#promptInput");
const sendButton = document.querySelector("#sendButton");
const newChatButton = document.querySelector("#newChatButton");
const deleteChatButton = document.querySelector("#deleteChatButton");
const agentStatus = document.querySelector("#agentStatus");
const agentUrlForm = document.querySelector("#agentUrlForm");
const agentUrlInput = document.querySelector("#agentUrlInput");
const clearHistoryButton = document.querySelector("#clearHistoryButton");

let state = loadState();
let agentUrl = loadAgentUrl();

function loadAgentUrl() {
  // Load the last saved agent URL so local test sessions survive refreshes.
  return localStorage.getItem(AGENT_URL_KEY) || DEFAULT_AGENT_URL;
}

function saveAgentUrl(value) {
  // Persist the agent base URL entered in the sidebar.
  agentUrl = value.trim().replace(/\/+$/, "");
  localStorage.setItem(AGENT_URL_KEY, agentUrl);
}

function createId() {
  // Create a stable id for chat sessions and LangGraph thread ids.
  if (crypto.randomUUID) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function createChat() {
  // Create a new empty chat session.
  const id = createId();
  return {
    id,
    threadId: id,
    title: "New Chat",
    messages: [],
    createdAt: new Date().toISOString(),
  };
}

function loadState() {
  // Restore saved chat sessions or initialize the first session.
  const raw = localStorage.getItem(STORAGE_KEY);
  if (raw) {
    try {
      const parsed = JSON.parse(raw);
      if (parsed.chats?.length) {
        return parsed;
      }
    } catch {
      localStorage.removeItem(STORAGE_KEY);
    }
  }

  const firstChat = createChat();
  return {
    activeChatId: firstChat.id,
    chats: [firstChat],
  };
}

function saveState() {
  // Persist all chat sessions and the active session id.
  localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

function activeChat() {
  // Return the selected chat, falling back to the first available session.
  return state.chats.find((chat) => chat.id === state.activeChatId) || state.chats[0];
}

function setActiveChat(id) {
  // Switch the visible chat session.
  state.activeChatId = id;
  saveState();
  render();
}

function addChat() {
  // Add a new chat session and focus the prompt box.
  const chat = createChat();
  state.chats.unshift(chat);
  state.activeChatId = chat.id;
  saveState();
  render();
  promptInput.focus();
}

function deleteActiveChat() {
  // Delete whichever chat is currently selected.
  const chat = activeChat();
  deleteChat(chat.id);
}

function deleteChat(id) {
  // Remove a chat session and ensure one session always remains.
  state.chats = state.chats.filter((item) => item.id !== id);
  if (!state.chats.length) {
    state.chats.push(createChat());
  }
  if (state.activeChatId === id || !activeChat()) {
    state.activeChatId = state.chats[0].id;
  }
  saveState();
  render();
}

function clearAllChatHistory() {
  // Reset history to a single new chat session.
  const chat = createChat();
  state = {
    activeChatId: chat.id,
    chats: [chat],
  };
  saveState();
  render();
}

function titleFromPrompt(prompt) {
  // Use the first prompt as a compact chat title.
  const compact = prompt.replace(/\s+/g, " ").trim();
  return compact.length > 42 ? `${compact.slice(0, 42)}...` : compact || "New Chat";
}

function addMessage(role, content, meta = null) {
  // Append a message to the active chat and update the title if needed.
  const chat = activeChat();
  chat.messages.push({
    role,
    content,
    meta,
    createdAt: new Date().toISOString(),
  });
  if (role === "user" && chat.title === "New Chat") {
    chat.title = titleFromPrompt(content);
  }
  saveState();
  render();
}

function renderChatList() {
  // Render the left-side list of saved chats.
  chatList.innerHTML = "";
  state.chats.forEach((chat) => {
    const item = document.createElement("div");
    item.className = `chat-item${chat.id === state.activeChatId ? " active" : ""}`;

    const button = document.createElement("button");
    button.type = "button";
    button.className = "chat-select-button";
    button.innerHTML = `<strong></strong><span></span>`;
    button.querySelector("strong").textContent = chat.title;
    button.querySelector("span").textContent = chat.threadId;
    button.addEventListener("click", () => setActiveChat(chat.id));

    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "chat-delete-button";
    deleteButton.title = "Delete chat";
    deleteButton.textContent = "x";
    deleteButton.addEventListener("click", (event) => {
      event.stopPropagation();
      deleteChat(chat.id);
    });

    item.appendChild(button);
    item.appendChild(deleteButton);
    chatList.appendChild(item);
  });
}

function renderMessages() {
  // Render messages for the active chat.
  const chat = activeChat();
  messages.innerHTML = "";

  if (!chat.messages.length) {
    const empty = document.createElement("div");
    empty.className = "message assistant";
    empty.textContent = "Start a Kubernetes troubleshooting conversation.";
    messages.appendChild(empty);
    return;
  }

  chat.messages.forEach((message) => {
    const bubble = document.createElement("div");
    bubble.className = `message ${message.role}`;
    bubble.textContent = message.content;

    if (message.meta) {
      const meta = document.createElement("div");
      meta.className = "meta";
      meta.textContent = message.meta;
      bubble.appendChild(meta);
    }

    messages.appendChild(bubble);
  });

  messages.scrollTop = messages.scrollHeight;
}

function render() {
  // Refresh all UI regions from current state.
  const chat = activeChat();
  chatTitle.textContent = chat.title;
  threadId.textContent = `Thread: ${chat.threadId}`;
  agentUrlInput.value = agentUrl;
  renderChatList();
  renderMessages();
}

async function sendPrompt(prompt) {
  // Send the prompt through the local Python proxy to the agent.
  const chat = activeChat();
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      prompt,
      thread_id: chat.threadId,
      agent_api_url: agentUrl,
    }),
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Agent request failed");
  }

  const elapsed = data.elapsed_seconds == null ? "" : `Completed in ${data.elapsed_seconds}s`;
  addMessage("assistant", data.answer || JSON.stringify(data, null, 2), elapsed);
}

async function checkHealth() {
  // Check whether the configured agent URL is reachable.
  try {
    const response = await fetch("/api/health", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        agent_api_url: agentUrl,
      }),
    });
    if (!response.ok) {
      throw new Error("unhealthy");
    }
    const data = await response.json();
    agentStatus.textContent = `Connected to ${data.agent_api_url}`;
  } catch {
    agentStatus.textContent = "Agent unavailable";
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const prompt = promptInput.value.trim();
  if (!prompt) {
    return;
  }

  promptInput.value = "";
  sendButton.disabled = true;
  addMessage("user", prompt);

  try {
    await sendPrompt(prompt);
  } catch (error) {
    addMessage("error", error.message || "Agent request failed");
  } finally {
    sendButton.disabled = false;
    promptInput.focus();
  }
});

newChatButton.addEventListener("click", addChat);
deleteChatButton.addEventListener("click", deleteActiveChat);
clearHistoryButton.addEventListener("click", clearAllChatHistory);
agentUrlForm.addEventListener("submit", (event) => {
  event.preventDefault();
  saveAgentUrl(agentUrlInput.value);
  checkHealth();
});

render();
checkHealth();

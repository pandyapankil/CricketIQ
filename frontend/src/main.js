import { marked } from 'marked';

// ── State ────────────────────────────────────────────────────────────
let sessionId = null;
let isLoading = false;

// ── DOM Elements ─────────────────────────────────────────────────────
const chatMessages = document.getElementById('chat-messages');
const chatInput = document.getElementById('chat-input');
const btnSend = document.getElementById('btn-send');
const btnNewChat = document.getElementById('btn-new-chat');
const welcomeScreen = document.getElementById('welcome-screen');
const quickActions = document.getElementById('quick-actions');

// ── Marked config ────────────────────────────────────────────────────
marked.setOptions({ breaks: true, gfm: true });

// ── API ──────────────────────────────────────────────────────────────
async function sendMessage(message) {
  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, session_id: sessionId }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || 'Failed to get response');
  }
  return res.json();
}

async function fetchSidebarData() {
  try {
    const [standingsRes, statsRes] = await Promise.all([
      fetch('/api/data/standings'),
      fetch('/api/data/season-stats'),
    ]);
    const standings = await standingsRes.json();
    const stats = await statsRes.json();
    renderSidebar(standings, stats);
  } catch (e) {
    console.error('Sidebar fetch error:', e);
  }
}

// ── Render Sidebar ───────────────────────────────────────────────────
function renderSidebar(standings, stats) {
  // Orange Cap
  document.getElementById('orange-cap-name').textContent = stats.orange_cap.player;
  document.getElementById('orange-cap-stat').textContent =
    `${stats.orange_cap.runs} runs · ${stats.orange_cap.team}`;
  // Purple Cap
  document.getElementById('purple-cap-name').textContent = stats.purple_cap.player;
  document.getElementById('purple-cap-stat').textContent =
    `${stats.purple_cap.wickets} wickets · ${stats.purple_cap.team}`;
  // Mini standings (top 4)
  const standingsEl = document.getElementById('mini-standings');
  standingsEl.innerHTML = standings.standings.slice(0, 4).map((t, i) => `
    <div class="standing-row">
      <span class="standing-pos q">${i + 1}</span>
      <span class="standing-team">${t.short}</span>
      <span class="standing-pts">${t.points} pts</span>
    </div>
  `).join('');
  // Season highlights
  const highlightsEl = document.getElementById('season-highlights');
  highlightsEl.innerHTML = `
    <div class="highlight-item"><span class="highlight-label">Highest Score</span><span class="highlight-value">${stats.highest_score.score} — ${stats.highest_score.player}</span></div>
    <div class="highlight-item"><span class="highlight-label">Best Bowling</span><span class="highlight-value">${stats.best_bowling.figures} — ${stats.best_bowling.player}</span></div>
    <div class="highlight-item"><span class="highlight-label">Most Sixes</span><span class="highlight-value">${stats.most_sixes.sixes} — ${stats.most_sixes.player}</span></div>
    <div class="highlight-item"><span class="highlight-label">Fastest 50</span><span class="highlight-value">${stats.fastest_fifty.balls} balls — ${stats.fastest_fifty.player}</span></div>
  `;
}

// ── Chat UI ──────────────────────────────────────────────────────────
function addMessage(text, role) {
  if (welcomeScreen) welcomeScreen.style.display = 'none';
  const msgDiv = document.createElement('div');
  msgDiv.className = `message ${role}`;
  const avatar = document.createElement('div');
  avatar.className = 'message-avatar';
  avatar.textContent = role === 'user' ? '👤' : '🏏';
  const content = document.createElement('div');
  content.className = 'message-content';
  if (role === 'ai') {
    content.innerHTML = marked.parse(text);
  } else {
    content.textContent = text;
  }
  msgDiv.appendChild(avatar);
  msgDiv.appendChild(content);
  chatMessages.appendChild(msgDiv);
  chatMessages.scrollTop = chatMessages.scrollHeight;
  return msgDiv;
}

function showTyping() {
  const msgDiv = document.createElement('div');
  msgDiv.className = 'message ai';
  msgDiv.id = 'typing-msg';
  msgDiv.innerHTML = `
    <div class="message-avatar">🏏</div>
    <div class="message-content">
      <div class="typing-indicator">
        <div class="dot"></div><div class="dot"></div><div class="dot"></div>
      </div>
    </div>
  `;
  chatMessages.appendChild(msgDiv);
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function removeTyping() {
  const el = document.getElementById('typing-msg');
  if (el) el.remove();
}

// ── Send Handler ─────────────────────────────────────────────────────
async function handleSend() {
  const text = chatInput.value.trim();
  if (!text || isLoading) return;
  isLoading = true;
  btnSend.disabled = true;
  chatInput.value = '';
  chatInput.style.height = 'auto';
  addMessage(text, 'user');
  showTyping();
  try {
    const data = await sendMessage(text);
    sessionId = data.session_id;
    removeTyping();
    addMessage(data.response, 'ai');
  } catch (err) {
    removeTyping();
    addMessage(`⚠️ Error: ${err.message}`, 'ai');
  } finally {
    isLoading = false;
    updateSendButton();
    chatInput.focus();
  }
}

function updateSendButton() {
  btnSend.disabled = !chatInput.value.trim() || isLoading;
}

// ── Event Listeners ──────────────────────────────────────────────────
chatInput.addEventListener('input', () => {
  updateSendButton();
  chatInput.style.height = 'auto';
  chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
});

chatInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    handleSend();
  }
});

btnSend.addEventListener('click', handleSend);

btnNewChat.addEventListener('click', () => {
  if (sessionId) {
    fetch('/api/chat/reset', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ session_id: sessionId }) });
  }
  sessionId = null;
  chatMessages.innerHTML = '';
  if (welcomeScreen) {
    chatMessages.appendChild(welcomeScreen);
    welcomeScreen.style.display = '';
  }
  chatInput.focus();
});

quickActions.addEventListener('click', (e) => {
  const chip = e.target.closest('.chip');
  if (chip) {
    chatInput.value = chip.dataset.query;
    updateSendButton();
    handleSend();
  }
});

// ── Init ─────────────────────────────────────────────────────────────
fetchSidebarData();
chatInput.focus();

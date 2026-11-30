// static/app.js

const $ = id => document.getElementById(id);
const api = async (url, opts) => { 
    const r = await fetch(url, opts); 
    if (r.status === 401) { window.location.href = '/login'; throw new Error('Unauthorized'); } 
    if (!r.ok) throw new Error(r.status); 
    return r.json(); 
};
const send = (url, method, body) => api(url, { method, headers: { 'Content-Type': 'application/json' }, body: body && JSON.stringify(body) });
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; };
const li = (cls, ...kids) => { const e = el('li', cls); e.append(...kids); return e; };
const note = (list, text) => list.append(li('', el('span', 'empty', text)));

// --- PAGE INITIALIZATION ---
document.addEventListener("DOMContentLoaded", () => {
    const pageId = document.body.dataset.page;
    let timer;

    if (pageId === 'dashboard') {
        const now = new Date(), h = now.getHours();
        $('greeting').textContent = `Good ${h < 12 ? 'morning' : h < 18 ? 'afternoon' : 'evening'}, Ethan`;
        $('date').textContent = now.toLocaleDateString(undefined, { weekday: 'long', month: 'long', day: 'numeric' });
        
        loadStats(); 
        loadWeather(); 
        loadQuick();
        
        // Refresh stats every 5 seconds ONLY on the dashboard
        timer = setInterval(loadStats, 5000); 
    } 
    else if (pageId === 'todos') { loadTodos(); }
    else if (pageId === 'notes') { loadNotes(); }
    else if (pageId === 'news') { loadNews(); }
    else if (pageId === 'quotes') { loadQuote(); }
    else if (pageId === 'security') { loadHealth(); }
});

/* --- DASHBOARD LOADERS --- */
function setMeter(key, value) {
  const v = Math.round(Number(value)), ok = !isNaN(v);
  $(key + '-stat').textContent = ok ? v + '%' : '--%';
  $(key + '-bar').style.width = (ok ? v : 0) + '%';
  $(key + '-bar').classList.toggle('hot', v >= 85);
}
async function loadStats() {
  try { const d = await api('/api/stats'); setMeter('cpu', d.cpu_percent); setMeter('ram', d.ram_percent); } catch (e) {}
}
async function loadWeather() {
  try {
    const w = await api('/api/weather');
    $('weather-temp').textContent = Math.round(w.temp) + '°';
    $('weather-desc').textContent = [w.description, w.city].filter(Boolean).join(' in ');
    $('weather-extra').textContent = `${w.humidity}% humidity, feels like ${w.feels_like}°`;
  } catch (e) { $('weather-temp').textContent = ''; $('weather-desc').textContent = 'Weather unavailable'; }
}
async function loadQuick() {
  const list = $('quick-todos'); list.replaceChildren();
  try {
    const pending = (await api('/api/todos')).filter(t => !t.completed).slice(0, 5);
    if (!pending.length) note(list, 'Nothing pending. Add a task when something comes up.');
    pending.forEach(t => list.append(li('', el('span', 'grow', t.task))));
  } catch (e) { note(list, 'Could not load tasks.'); }
}

/* --- TASKS LOADERS --- */
async function loadTodos() {
  const list = $('todo-list'); list.replaceChildren();
  try {
    const todos = await api('/api/todos');
    if (!todos.length) note(list, 'No tasks yet. Add your first one above.');
    const now = new Date();
    todos.forEach(t => {
      const box = el('button', 'check');
      box.setAttribute('aria-label', t.completed ? 'Mark not done' : 'Mark done');
      box.onclick = async () => { await send(`/api/todos/${t.id}`, 'PUT'); loadTodos(); };
      const row = li(t.completed ? 'done' : '', box, el('span', 'grow', t.task));
      if (t.due_date) {
        const due = new Date(t.due_date), late = !t.completed && due < now;
        row.append(el('span', 'due' + (late ? ' late' : ''), (late ? 'Overdue, ' : '') + due.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' })));
      }
      list.append(row);
    });
  } catch (e) { note(list, 'Could not load tasks.'); }
}
if ($('add-form')) {
    $('add-form').onsubmit = async e => {
      e.preventDefault();
      const task = $('new-task').value.trim(), due = $('new-due-date').value;
      if (!task) return;
      try {
        await send('/api/todos', 'POST', { task, due_date: due ? new Date(due).toISOString() : null });
        $('new-task').value = ''; $('new-due-date').value = ''; loadTodos();
      } catch (err) { alert('Could not add the task. Try again.'); }
    };
}

/* --- NOTES LOADERS --- */
async function loadNotes() {
  const list = $('notes-list'); list.replaceChildren();
  try {
    const notes = await api('/api/notes');
    if (!notes.length) note(list, 'No notes yet. Write your first one above.');
    notes.forEach(n => {
      const open = el('a', 'link', 'Open'); open.href = `/notes/${encodeURIComponent(n.filename)}`; open.target = '_blank'; open.rel = 'noopener';
      const del = el('button', 'btn small ghost', 'Delete');
      del.onclick = async () => { if (confirm(`Delete "${n.title}"?`)) { await send(`/api/notes/${n.id}`, 'DELETE'); loadNotes(); } };
      list.append(li('', el('span', 'grow', n.title), open, del));
    });
  } catch (e) { note(list, 'Could not load notes.'); }
}
if ($('note-form')) {
    $('note-form').onsubmit = async e => {
      e.preventDefault();
      const title = $('note-title').value.trim(), content = $('note-content').value.trim();
      if (!title || !content) return;
      try { await send('/api/notes', 'POST', { title, content }); $('note-title').value = ''; $('note-content').value = ''; loadNotes(); }
      catch (err) { alert('Could not save the note. Try again.'); }
    };
}

/* --- NEWS LOADERS --- */
const NEWS = [['crime', 'Crime', 'var(--bad)'], ['finance', 'Finance', 'var(--gold)'], ['politics', 'Politics', 'var(--ok)'], ['general', 'Other headlines', 'var(--dim)']];
async function loadNews() {
  const grid = $('news-grid'); grid.replaceChildren(el('p', 'sub', 'Loading'));
  try {
    const news = await api('/api/news'); grid.replaceChildren();
    for (const [key, name, color] of NEWS) {
      const items = news[key] || []; if (!items.length) continue;
      const group = el('div', 'news-group'); group.style.setProperty('--c', color);
      group.append(el('h2', '', name));
      items.forEach(a => {
        const link = el('a', 'news-item'); link.href = /^https?:\/\//.test(a.link) ? a.link : '#'; link.target = '_blank'; link.rel = 'noopener';
        link.append(el('strong', '', a.title)); if (a.summary) link.append(el('p', '', a.summary));
        group.append(link);
      });
      grid.append(group);
    }
    if (!grid.children.length) grid.append(el('p', 'sub', 'No headlines right now.'));
  } catch (e) { grid.replaceChildren(el('p', 'sub', 'Could not load the news.')); }
}

/* --- QUOTES LOADERS --- */
async function loadQuote() {
  try { const q = await api('/api/quotes'); $('quote-text').textContent = q.quote; $('quote-author').textContent = q.author; }
  catch (e) { $('quote-text').textContent = 'Could not load a quote.'; $('quote-author').textContent = ''; }
}
if ($('new-quote')) {
    $('new-quote').onclick = loadQuote;
}

/* --- HEALTH LOADERS --- */
async function loadHealth() {
  const list = $('security-list'); list.replaceChildren();
  try {
    const d = await api('/api/security'), p = d.power;
    $('sys-battery').textContent = p.percent === null ? 'Mains' : p.percent + '%';
    $('sys-plugged').textContent = p.percent === null ? 'No battery' : p.plugged_in ? 'Plugged in' : 'On battery' + (p.time_left ? `, ${p.time_left} min left` : '');
    $('sys-uptime').textContent = d.uptime_hours + ' hrs';
    $('sys-load').textContent = `${d.load['1min']} / ${d.load['5min']} / ${d.load['15min']}`;
    $('disk-used').textContent = `${d.disk.used_gb} / ${d.disk.total_gb} GB`;
    $('disk-free').textContent = `${d.disk.free_gb} GB free`;
    $('disk-bar').style.width = d.disk.percent_used + '%';
    $('disk-bar').classList.toggle('hot', d.disk.percent_used > 85);
    $('net-recv').textContent = d.network.recv_mb + ' MB in';
    $('net-sent').textContent = d.network.sent_mb + ' MB out';
    for (const [name, s] of Object.entries(d.services || {})) {
      const row = li(s.status ? '' : 'down', el('span', 'dot'), el('span', 'grow', name), el('span', 'port num', ':' + s.port), el('span', 'state', s.status ? 'Online' : 'Offline'));
      list.append(row);
    }
  } catch (e) { note(list, 'Could not reach the health check.'); }
}

/* --- AUTH & SESSION LOGIC --- */
async function logout() {
    await fetch('/api/logout');
    window.location.href = '/login';
}

// Inactivity Timer (15 minutes)
let idleTime = 0;
setInterval(() => {
    idleTime++;
    if (idleTime >= 15) { 
        logout();
    }
}, 60000); 

// Reset timer on activity
['mousemove', 'keydown', 'click', 'scroll'].forEach(evt => {
    document.addEventListener(evt, () => { idleTime = 0; });
});

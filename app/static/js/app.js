/**
 * Homelab Portal - Main Application
 * Modern ES6+ architecture with modular components
 */

import { get, post, put, delete: del } from './api.js';

/**
 * DOM Utilities
 */
const $ = (selector, context = document) => context.querySelector(selector);
const $$ = (selector, context = document) => [...context.querySelectorAll(selector)];

const createEl = (tag, className, text) => {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
};

/**
 * State Management
 */
const state = {
  currentPage: null,
  refreshIntervals: new Map(),
  toasts: [],
};

/**
 * Toast Notification System
 */
class ToastManager {
  constructor() {
    this.container = this.createContainer();
  }

  createContainer() {
    let container = $('.toast-container');
    if (!container) {
      container = createEl('div', 'toast-container');
      document.body.appendChild(container);
    }
    return container;
  }

  show(message, type = 'info', duration = 5000) {
    const toast = createEl('div', `toast toast--${type}`);
    toast.innerHTML = `
      <span class="toast__icon" aria-hidden="true">${this.getIcon(type)}</span>
      <span class="toast__message">${this.escapeHtml(message)}</span>
      <button class="toast__close" aria-label="Dismiss">&times;</button>
    `;

    toast.querySelector('.toast__close').addEventListener('click', () => this.dismiss(toast));
    
    this.container.appendChild(toast);
    
    // Auto-dismiss
    const timer = setTimeout(() => this.dismiss(toast), duration);
    toast._dismissTimer = timer;

    return toast;
  }

  dismiss(toast) {
    if (toast._dismissTimer) clearTimeout(toast._dismissTimer);
    toast.style.animation = 'slideIn 0.3s ease reverse';
    toast.addEventListener('animationend', () => toast.remove());
  }

  getIcon(type) {
    const icons = {
      success: '✓',
      error: '✕',
      warning: '⚠',
      info: 'ℹ',
    };
    return icons[type] || icons.info;
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

const toast = new ToastManager();

/**
 * Loading State Manager
 */
function showLoading(element, skeleton = false) {
  if (skeleton) {
    element.innerHTML = '<div class="skeleton" style="height: 100px;"></div>';
  } else {
    element.innerHTML = `
      <div class="loading">
        <div class="loading__spinner" aria-hidden="true"></div>
        <span>Loading...</span>
      </div>
    `;
  }
}

function showEmpty(element, message, icon = '📭') {
  element.innerHTML = `
    <div class="empty-state">
      <div class="empty-state__icon" aria-hidden="true">${icon}</div>
      <h3 class="empty-state__title">Nothing here yet</h3>
      <p class="empty-state__description">${message}</p>
    </div>
  `;
}

function showError(element, message) {
  element.innerHTML = `
    <div class="empty-state">
      <div class="empty-state__icon" aria-hidden="true">⚠</div>
      <h3 class="empty-state__title">Error</h3>
      <p class="empty-state__description">${message}</p>
    </div>
  `;
}

/**
 * Format utilities
 */
const format = {
  date(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
  },

  dateTime(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    return date.toLocaleString(undefined, { 
      month: 'short', 
      day: 'numeric', 
      hour: 'numeric', 
      minute: '2-digit' 
    });
  },

  relativeTime(dateStr) {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now - date;
    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (seconds < 60) return 'just now';
    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    if (days < 7) return `${days}d ago`;
    return this.date(dateStr);
  },

  fileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  },

  percent(value) {
    return Math.round(Number(value)) + '%';
  },
};

/**
 * Component: Stats Dashboard
 */
class StatsDashboard {
  constructor() {
    this.elements = {
      cpu: { stat: $('#cpu-stat'), bar: $('#cpu-bar') },
      ram: { stat: $('#ram-stat'), bar: $('#ram-bar') },
    };
    this.interval = null;
  }

  async load() {
    try {
      const data = await get('/api/stats');
      this.update('cpu', data.cpu_percent);
      this.update('ram', data.ram_percent);
    } catch (error) {
      console.error('Failed to load stats:', error);
    }
  }

  update(key, value) {
    const { stat, bar } = this.elements[key];
    const v = Math.round(Number(value));
    const ok = !isNaN(v);
    
    if (stat) stat.textContent = ok ? `${v}%` : '--%';
    if (bar) {
      bar.style.width = ok ? `${v}%` : '0%';
      bar.classList.toggle('stat-card__progress-bar--hot', v >= 85);
    }
  }

  startAutoRefresh(intervalMs = 5000) {
    this.stopAutoRefresh();
    this.interval = setInterval(() => this.load(), intervalMs);
  }

  stopAutoRefresh() {
    if (this.interval) {
      clearInterval(this.interval);
      this.interval = null;
    }
  }
}

/**
 * Component: Weather
 */
class WeatherWidget {
  constructor() {
    this.elements = {
      temp: $('#weather-temp'),
      desc: $('#weather-desc'),
      extra: $('#weather-extra'),
    };
  }

  async load() {
    try {
      const data = await get('/api/weather');
      this.render(data);
    } catch (error) {
      this.renderError();
    }
  }

  render(data) {
    const { temp, description, city, humidity, feels_like, wind_speed } = data;
    if (this.elements.temp) this.elements.temp.textContent = `${Math.round(temp)}°`;
    if (this.elements.desc) this.elements.desc.textContent = `${description}${city ? ` in ${city}` : ''}`;
    if (this.elements.extra) {
      this.elements.extra.textContent = `${humidity}% humidity, feels like ${feels_like}°C, ${wind_speed} m/s wind`;
    }
  }

  renderError() {
    if (this.elements.temp) this.elements.temp.textContent = '--';
    if (this.elements.desc) this.elements.desc.textContent = 'Weather unavailable';
    if (this.elements.extra) this.elements.extra.textContent = '';
  }
}

/**
 * Component: Quick Tasks (Dashboard)
 */
class QuickTasks {
  constructor() {
    this.list = $('#quick-todos');
  }

  async load() {
    if (!this.list) return;
    showLoading(this.list);

    try {
      const todos = await get('/api/todos');
      const pending = todos.filter(t => !t.completed).slice(0, 5);
      this.render(pending);
    } catch (error) {
      showError(this.list, 'Could not load tasks');
    }
  }

  render(todos) {
    if (!todos.length) {
      showEmpty(this.list, 'Nothing pending. Add a task when something comes up.', '✅');
      return;
    }

    this.list.innerHTML = todos.map(todo => `
      <li class="list__item">
        <span class="list__item-title">${this.escapeHtml(todo.task)}</span>
        ${todo.due_date ? `<span class="due-date ${new Date(todo.due_date) < new Date() && !todo.completed ? 'due-date--overdue' : ''}">${format.dateTime(todo.due_date)}</span>` : ''}
      </li>
    `).join('');
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

/**
 * Component: Tasks Page
 */
class TasksManager {
  constructor() {
    this.list = $('#todo-list');
    this.form = $('#add-form');
    this.input = $('#new-task');
    this.dueInput = $('#new-due-date');
  }

  init() {
    this.bindEvents();
    this.load();
  }

  bindEvents() {
    if (this.form) {
      this.form.addEventListener('submit', (e) => this.handleSubmit(e));
    }
  }

  async handleSubmit(e) {
    e.preventDefault();
    const task = this.input.value.trim();
    const due = this.dueInput.value;
    
    if (!task) return;

    const submitBtn = this.form.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = 'Adding...';

    try {
      await post('/api/todos', { 
        task, 
        due_date: due ? new Date(due).toISOString() : null 
      });
      this.input.value = '';
      this.dueInput.value = '';
      await this.load();
      toast.show('Task added successfully', 'success');
    } catch (error) {
      toast.show(error.message || 'Could not add task', 'error');
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = originalText;
    }
  }

  async load() {
    if (!this.list) return;
    showLoading(this.list, true);

    try {
      const todos = await get('/api/todos');
      this.render(todos);
    } catch (error) {
      showError(this.list, 'Could not load tasks');
    }
  }

  render(todos) {
    if (!todos.length) {
      showEmpty(this.list, 'No tasks yet. Add your first one above.', '📝');
      return;
    }

    const now = new Date();
    this.list.innerHTML = todos.map(todo => {
      const due = todo.due_date ? new Date(todo.due_date) : null;
      const isOverdue = due && !todo.completed && due < now;
      
      return `
        <li class="list__item ${todo.completed ? 'list__item--completed' : ''}">
          <button class="checkbox ${todo.completed ? 'checkbox--checked' : ''}" 
                  data-id="${todo.id}" 
                  aria-label="${todo.completed ? 'Mark not done' : 'Mark done'}"
                  aria-pressed="${todo.completed}"></button>
          <div class="list__item-content">
            <div class="list__item-title">${this.escapeHtml(todo.task)}</div>
            ${due ? `
              <div class="list__item-meta">
                <span class="due-date ${isOverdue ? 'due-date--overdue' : ''}">
                  ${isOverdue ? 'Overdue, ' : ''}${format.dateTime(todo.due_date)}
                </span>
              </div>
            ` : ''}
          </div>
          <button class="btn btn--ghost btn--sm" data-delete="${todo.id}" aria-label="Delete task">🗑</button>
        </li>
      `;
    }).join('');

    // Bind checkbox and delete events
    this.list.querySelectorAll('.checkbox').forEach(btn => {
      btn.addEventListener('click', (e) => this.handleToggle(e.currentTarget));
    });
    this.list.querySelectorAll('[data-delete]').forEach(btn => {
      btn.addEventListener('click', (e) => this.handleDelete(e.currentTarget));
    });
  }

  async handleToggle(btn) {
    const id = parseInt(btn.dataset.id, 10);
    const wasCompleted = btn.classList.contains('checkbox--checked');
    
    // Optimistic update
    btn.classList.toggle('checkbox--checked');
    btn.setAttribute('aria-pressed', !wasCompleted);
    const listItem = btn.closest('.list__item');
    listItem.classList.toggle('list__item--completed');

    try {
      const { completed } = await put(`/api/todos/${id}`);
      // Server confirms - update matches
      if (completed !== !wasCompleted) {
        // Revert if server disagrees
        btn.classList.toggle('checkbox--checked');
        btn.setAttribute('aria-pressed', wasCompleted);
        listItem.classList.toggle('list__item--completed');
      }
    } catch (error) {
      // Revert on error
      btn.classList.toggle('checkbox--checked');
      btn.setAttribute('aria-pressed', wasCompleted);
      listItem.classList.toggle('list__item--completed');
      toast.show(error.message || 'Could not update task', 'error');
    }
  }

  async handleDelete(btn) {
    const id = parseInt(btn.dataset.delete, 10);
    const listItem = btn.closest('.list__item');
    
    if (!confirm('Delete this task?')) return;

    // Optimistic removal
    listItem.style.opacity = '0.5';
    listItem.style.pointerEvents = 'none';

    try {
      await del(`/api/todos/${id}`);
      listItem.remove();
      toast.show('Task deleted', 'success');
      
      // Check if list is empty
      if (!this.list.querySelector('.list__item')) {
        showEmpty(this.list, 'No tasks yet. Add your first one above.', '📝');
      }
    } catch (error) {
      listItem.style.opacity = '';
      listItem.style.pointerEvents = '';
      toast.show(error.message || 'Could not delete task', 'error');
    }
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

/**
 * Component: Notes Manager
 */
class NotesManager {
  constructor() {
    this.list = $('#notes-list');
    this.form = $('#note-form');
    this.titleInput = $('#note-title');
    this.contentInput = $('#note-content');
  }

  init() {
    this.bindEvents();
    this.load();
  }

  bindEvents() {
    if (this.form) {
      this.form.addEventListener('submit', (e) => this.handleSubmit(e));
    }
  }

  async handleSubmit(e) {
    e.preventDefault();
    const title = this.titleInput.value.trim();
    const content = this.contentInput.value.trim();
    
    if (!title || !content) return;

    const submitBtn = this.form.querySelector('button[type="submit"]');
    const originalText = submitBtn.textContent;
    submitBtn.disabled = true;
    submitBtn.textContent = 'Saving...';

    try {
      await post('/api/notes', { title, content });
      this.titleInput.value = '';
      this.contentInput.value = '';
      await this.load();
      toast.show('Note saved', 'success');
    } catch (error) {
      toast.show(error.message || 'Could not save note', 'error');
    } finally {
      submitBtn.disabled = false;
      submitBtn.textContent = originalText;
    }
  }

  async load() {
    if (!this.list) return;
    showLoading(this.list, true);

    try {
      const notes = await get('/api/notes');
      this.render(notes);
    } catch (error) {
      showError(this.list, 'Could not load notes');
    }
  }

  render(notes) {
    if (!notes.length) {
      showEmpty(this.list, 'No notes yet. Write your first one above.', '📄');
      return;
    }

    this.list.innerHTML = notes.map(note => `
      <li class="list__item">
        <div class="list__item-content">
          <div class="list__item-title">${this.escapeHtml(note.title)}</div>
          <div class="list__item-meta">
            <span class="badge badge--info">${format.relativeTime(note.created_at)}</span>
          </div>
        </div>
        <div class="list__item-actions">
          <a href="/notes/file/${encodeURIComponent(note.filename)}" 
             class="btn btn--ghost btn--sm" 
             target="_blank" 
             rel="noopener">Open</a>
          <button class="btn btn--ghost btn--sm btn--danger" data-delete="${note.id}" aria-label="Delete note">🗑</button>
        </div>
      </li>
    `).join('');

    this.list.querySelectorAll('[data-delete]').forEach(btn => {
      btn.addEventListener('click', (e) => this.handleDelete(e.currentTarget));
    });
  }

  async handleDelete(btn) {
    const id = parseInt(btn.dataset.delete, 10);
    const listItem = btn.closest('.list__item');
    
    if (!confirm('Delete this note?')) return;

    listItem.style.opacity = '0.5';
    listItem.style.pointerEvents = 'none';

    try {
      await del(`/api/notes/${id}`);
      listItem.remove();
      toast.show('Note deleted', 'success');
      
      if (!this.list.querySelector('.list__item')) {
        showEmpty(this.list, 'No notes yet. Write your first one above.', '📄');
      }
    } catch (error) {
      listItem.style.opacity = '';
      listItem.style.pointerEvents = '';
      toast.show(error.message || 'Could not delete note', 'error');
    }
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

/**
 * Component: News Feed
 */
class NewsFeed {
  constructor() {
    this.grid = $('#news-grid');
  }

  async load() {
    if (!this.grid) return;
    showLoading(this.grid, true);

    try {
      const data = await get('/api/news');
      this.render(data);
    } catch (error) {
      showError(this.grid, 'Could not load news');
    }
  }

  render(data) {
    const sections = [
      { key: 'crime', title: 'Crime & Safety', color: 'var(--color-danger)', icon: '🔴' },
      { key: 'finance', title: 'Finance & Business', color: 'var(--color-warning)', icon: '💰' },
      { key: 'politics', title: 'Politics & Government', color: 'var(--color-success)', icon: '🏛️' },
      { key: 'general', title: 'Other Headlines', color: 'var(--color-text-muted)', icon: '📰' },
    ];

    let hasContent = false;
    this.grid.innerHTML = sections.map(({ key, title, color, icon }) => {
      const items = data[key] || [];
      if (!items.length) return '';
      
      hasContent = true;
      return `
        <section class="news-section" style="border-left: 4px solid ${color};">
          <header class="news-section__header">
            <span class="news-section__dot" style="background: ${color};"></span>
            <h2 class="news-section__title">${icon} ${title}</h2>
          </header>
          ${items.slice(0, 5).map(item => `
            <a href="${this.escapeHtml(item.link)}" class="news-item" target="_blank" rel="noopener">
              <div class="news-item__title">${this.escapeHtml(item.title)}</div>
              ${item.summary ? `<div class="news-item__summary">${this.escapeHtml(item.summary)}</div>` : ''}
            </a>
          `).join('')}
        </section>
      `;
    }).join('');

    if (!hasContent) {
      showEmpty(this.grid, 'No headlines available at this time.', '📰');
    }
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

/**
 * Component: Quotes
 */
class QuotesWidget {
  constructor() {
    this.textEl = $('#quote-text');
    this.authorEl = $('#quote-author');
    this.btn = $('#new-quote');
  }

  init() {
    if (this.btn) {
      this.btn.addEventListener('click', () => this.load());
    }
    this.load();
  }

  async load() {
    if (!this.textEl) return;
    
    this.textEl.textContent = 'Loading…';
    this.authorEl.textContent = '';

    try {
      const data = await get('/api/quotes');
      this.textEl.textContent = data.quote;
      this.authorEl.textContent = data.author ? `— ${data.author}` : '';
    } catch (error) {
      this.textEl.textContent = 'Could not load a quote.';
      this.authorEl.textContent = '';
    }
  }
}

/**
 * Component: System Health
 */
class HealthMonitor {
  constructor() {
    this.elements = {
      battery: $('#sys-battery'),
      plugged: $('#sys-plugged'),
      uptime: $('#sys-uptime'),
      load: $('#sys-load'),
      diskUsed: $('#disk-used'),
      diskFree: $('#disk-free'),
      diskBar: $('#disk-bar'),
      netRecv: $('#net-recv'),
      netSent: $('#net-sent'),
      services: $('#security-list'),
    };
  }

  async load() {
    try {
      const data = await get('/api/security');
      this.render(data);
    } catch (error) {
      showError(this.elements.services, 'Could not load health data');
    }
  }

  render(data) {
    const { power, uptime_hours, load, disk, network, services } = data;

    // Hardware
    if (this.elements.battery) {
      this.elements.battery.textContent = power.percent === null ? 'Mains' : `${power.percent}%`;
    }
    if (this.elements.plugged) {
      if (power.percent === null) {
        this.elements.plugged.textContent = 'No battery';
      } else {
        this.elements.plugged.textContent = power.plugged_in ? 'Plugged in' : `On battery${power.time_left ? `, ${power.time_left} min left` : ''}`;
      }
    }
    if (this.elements.uptime) this.elements.uptime.textContent = `${uptime_hours} hrs`;
    if (this.elements.load) this.elements.load.textContent = `${load['1min']} / ${load['5min']} / ${load['15min']}`;

    // Storage
    if (this.elements.diskUsed) this.elements.diskUsed.textContent = `${disk.used_gb} / ${disk.total_gb} GB`;
    if (this.elements.diskFree) this.elements.diskFree.textContent = `${disk.free_gb} GB free`;
    if (this.elements.diskBar) {
      this.elements.diskBar.style.width = `${disk.percent_used}%`;
      this.elements.diskBar.classList.toggle('stat-card__progress-bar--hot', disk.percent_used > 85);
    }

    // Network
    if (this.elements.netRecv) this.elements.netRecv.textContent = `${network.recv_mb} MB in`;
    if (this.elements.netSent) this.elements.netSent.textContent = `${network.sent_mb} MB out`;

    // Services
    if (this.elements.services) {
      this.elements.services.innerHTML = Object.entries(services || {}).map(([name, s]) => `
        <li class="service-item ${s.status ? '' : 'service-item--down'}">
          <span class="service-item__status" aria-hidden="true"></span>
          <span class="service-item__name">${this.escapeHtml(name)}</span>
          <span class="service-item__port">:${s.port}</span>
          <span class="service-item__state">${s.status ? 'Online' : 'Offline'}</span>
        </li>
      `).join('');
    }
  }

  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }
}

/**
 * Navigation & Page Management
 */
class PageManager {
  constructor() {
    this.pages = {
      dashboard: () => this.initDashboard(),
      tasks: () => this.initTasks(),
      notes: () => this.initNotes(),
      news: () => this.initNews(),
      quotes: () => this.initQuotes(),
      health: () => this.initHealth(),
    };
    this.currentInit = null;
    this.cleanupFns = [];
  }

  init() {
    this.bindNavigation();
    this.loadInitialPage();
  }

  bindNavigation() {
    // Handle sidebar navigation
    document.addEventListener('click', (e) => {
      const navLink = e.target.closest('.nav-item[href]');
      if (navLink && !navLink.href.includes('logout') && !navLink.target) {
        e.preventDefault();
        const href = navLink.getAttribute('href');
        this.navigate(href);
      }
    });

    // Handle logout
    document.addEventListener('click', async (e) => {
      if (e.target.closest('[onclick*="logout"]') || e.target.closest('[href="#logout"]')) {
        e.preventDefault();
        await this.logout();
      }
    });
  }

  async navigate(url) {
    // Use History API for SPA-like navigation
    if (url !== window.location.pathname) {
      history.pushState(null, '', url);
      await this.loadPage(url);
    }
  }

  async loadPage(url) {
    try {
      // For now, do full page reload since we're using server-side templates
      // In a full SPA, we'd fetch HTML fragments
      window.location.href = url;
    } catch (error) {
      console.error('Navigation error:', error);
    }
  }

  loadInitialPage() {
    const pageId = document.body.dataset.page;
    if (pageId && this.pages[pageId]) {
      this.pages[pageId]();
    }
  }

  // Page initializers
  initDashboard() {
    this.stats = new StatsDashboard();
    this.weather = new WeatherWidget();
    this.quickTasks = new QuickTasks();

    this.stats.load();
    this.weather.load();
    this.quickTasks.load();

    this.stats.startAutoRefresh(5000);
    this.cleanupFns.push(() => this.stats.stopAutoRefresh());
  }

  initTasks() {
    this.tasks = new TasksManager();
    this.tasks.init();
  }

  initNotes() {
    this.notes = new NotesManager();
    this.notes.init();
  }

  initNews() {
    this.news = new NewsFeed();
    this.news.load();
  }

  initQuotes() {
    this.quotes = new QuotesWidget();
    this.quotes.init();
  }

  initHealth() {
    this.health = new HealthMonitor();
    this.health.load();
  }

  async logout() {
    try {
      await post('/api/logout');
      window.location.href = '/login';
    } catch (error) {
      toast.show('Logout failed', 'error');
    }
  }

  cleanup() {
    this.cleanupFns.forEach(fn => fn());
    this.cleanupFns = [];
  }
}

/**
 * Inactivity Timer
 */
class InactivityTimer {
  constructor(timeoutMinutes = 15, warningMinutes = 1) {
    this.timeoutMs = timeoutMinutes * 60 * 1000;
    this.warningMs = warningMinutes * 60 * 1000;
    this.idleTime = 0;
    this.warningShown = false;
    this.interval = null;
    this.warningToast = null;
  }

  start() {
    this.reset();
    this.interval = setInterval(() => this.tick(), 60000); // Check every minute
    
    // Reset on activity
    ['mousemove', 'keydown', 'click', 'scroll', 'touchstart'].forEach(event => {
      document.addEventListener(event, () => this.reset(), { passive: true });
    });
  }

  reset() {
    this.idleTime = 0;
    this.warningShown = false;
    if (this.warningToast) {
      this.warningToast.dismiss();
      this.warningToast = null;
    }
  }

  tick() {
    this.idleTime += 60000; // 1 minute
    
    const remaining = this.timeoutMs - this.idleTime;
    
    if (remaining <= this.warningMs && remaining > 0 && !this.warningShown) {
      this.showWarning(remaining);
    } else if (this.idleTime >= this.timeoutMs) {
      this.logout();
    }
  }

  showWarning(remainingMs) {
    const minutes = Math.ceil(remainingMs / 60000);
    this.warningToast = toast.show(
      `Session expires in ${minutes} minute${minutes !== 1 ? 's' : ''}. Move mouse to extend.`,
      'warning',
      0 // Don't auto-dismiss
    );
    this.warningShown = true;
  }

  async logout() {
    this.stop();
    try {
      await post('/api/logout');
      window.location.href = '/login';
    } catch {
      window.location.href = '/login';
    }
  }

  stop() {
    if (this.interval) {
      clearInterval(this.interval);
      this.interval = null;
    }
  }
}

/**
 * Initialize Application
 */
function initApp() {
  // Initialize page manager
  window.pageManager = new PageManager();
  window.pageManager.init();

  // Initialize inactivity timer (only on authenticated pages)
  if (document.body.dataset.page !== 'login') {
    window.inactivityTimer = new InactivityTimer(15, 1);
    window.inactivityTimer.start();
  }

  // Handle page unload
  window.addEventListener('beforeunload', () => {
    if (window.pageManager) window.pageManager.cleanup();
    if (window.inactivityTimer) window.inactivityTimer.stop();
  });

  console.log('Homelab Portal initialized');
}

// Start when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initApp);
} else {
  initApp();
}

export { PageManager, InactivityTimer, toast, format };
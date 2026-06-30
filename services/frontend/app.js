// ── КОНФИГУРАЦИЯ ─────────────────────────────────────────────
// Все запросы идут на тот же хост (nginx проксирует /api/ → FastAPI)
const API = '';

// ── СОСТОЯНИЕ ПРИЛОЖЕНИЯ ──────────────────────────────────────
const S = {
  token:     localStorage.getItem('ic_token') || null,
  email:     localStorage.getItem('ic_email') || null,
  pollTimer: null,
  authMode:  'login',   // 'login' | 'register'
  files:     [],        // выбранные файлы (max 3)
};

// ── ТЕМА ─────────────────────────────────────────────────────
(function initTheme() {
  const saved = localStorage.getItem('ic_theme');
  if (saved) document.documentElement.setAttribute('data-theme', saved);
})();

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme');
  const next = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('ic_theme', next);
}

// ── ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ───────────────────────────────────

// Показать сообщение в блоке с id
function showMsg(id, text, type) {
  const el = document.getElementById(id);
  el.textContent = text;
  el.className = 'msg ' + type;
}

// Скрыть блок сообщения
function hideMsg(id) {
  const el = document.getElementById(id);
  el.className = 'msg hidden';
}

// Универсальный fetch-запрос к API
// path    — путь, например '/api/v1/users/login'
// opts    — объект с method, body и т.д.
// Автоматически добавляет токен авторизации если он есть
async function apiRequest(path, opts = {}) {
  const headers = {};

  // Если тело запроса — не файлы (FormData), ставим JSON-заголовок
  if (!(opts.body instanceof FormData)) {
    headers['Content-Type'] = 'application/json';
  }

  // Если пользователь вошёл — добавляем токен
  if (S.token) {
    headers['Authorization'] = 'Bearer ' + S.token;
  }

  const response = await fetch(API + path, { ...opts, headers });
  const data = await response.json().catch(() => ({}));

  // Если сервер вернул ошибку — выбрасываем её
  if (!response.ok) {
    throw new Error(data.detail || 'Ошибка ' + response.status);
  }

  return data;
}

// ── АВТОРИЗАЦИЯ ───────────────────────────────────────────────

// Переключение вкладок "Вход" / "Регистрация"
function switchTab(mode) {
  S.authMode = mode;
  hideMsg('auth-msg');

  document.getElementById('tab-login').classList.toggle('active', mode === 'login');
  document.getElementById('tab-register').classList.toggle('active', mode === 'register');

  const btn = document.getElementById('auth-submit-btn');
  btn.textContent = mode === 'login' ? 'Войти' : 'Зарегистрироваться';
}

// Нажатие на кнопку входа/регистрации
async function submitAuth() {
  const email    = document.getElementById('authEmail').value.trim();
  const password = document.getElementById('authPassword').value;

  if (!email || !password) {
    return showMsg('auth-msg', 'Заполни email и пароль', 'err');
  }

  const btn = document.getElementById('auth-submit-btn');
  btn.disabled = true;
  btn.textContent = 'Подождите...';

  try {
    if (S.authMode === 'register') {
      // Регистрация
      await apiRequest('/api/v1/users/register', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      showMsg('auth-msg', 'Аккаунт создан! Теперь войди.', 'ok');
      switchTab('login');

    } else {
      // Вход
      const data = await apiRequest('/api/v1/users/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });

      // Сохраняем токен и email
      S.token = data.access_token;
      S.email = email;
      localStorage.setItem('ic_token', S.token);
      localStorage.setItem('ic_email', S.email);

      enterApp();
    }
  } catch (e) {
    showMsg('auth-msg', e.message, 'err');
  } finally {
    btn.disabled = false;
    btn.textContent = S.authMode === 'login' ? 'Войти' : 'Зарегистрироваться';
  }
}

// Переход в основное приложение после входа
function enterApp() {
  document.getElementById('page-auth').classList.remove('active');
  document.getElementById('page-main').classList.add('active');
  document.getElementById('header-email').textContent = S.email;
  showSection('upload');
}

// Выход из аккаунта
function logout() {
  S.token = null;
  S.email = null;
  S.files = [];
  localStorage.removeItem('ic_token');
  localStorage.removeItem('ic_email');
  clearInterval(S.pollTimer);

  document.getElementById('page-main').classList.remove('active');
  document.getElementById('page-auth').classList.add('active');

  // Сбрасываем форму
  document.getElementById('authEmail').value    = '';
  document.getElementById('authPassword').value = '';
  hideMsg('auth-msg');
}

// Если токен уже есть (пользователь зашёл ранее) — сразу в приложение
if (S.token && S.email) {
  enterApp();
}

// Нажатие Enter в форме входа
document.addEventListener('keydown', e => {
  if (e.key === 'Enter') {
    const authPage = document.getElementById('page-auth');
    if (authPage.classList.contains('active')) submitAuth();
  }
});

// ── НАВИГАЦИЯ МЕЖДУ СЕКЦИЯМИ ──────────────────────────────────
function showSection(name) {
  // Убираем активный класс у всех секций и кнопок навигации
  document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));

  document.getElementById('section-' + name).classList.add('active');
  document.getElementById('nav-' + name).classList.add('active');

  // При переходе в историю — сразу загружаем
  if (name === 'history') loadHistory();
}

// ── ЗАГРУЗКА ФАЙЛОВ ───────────────────────────────────────────

// Пользователь выбрал файлы через диалог
document.getElementById('fileInput').addEventListener('change', function () {
  handleFiles(Array.from(this.files));
});

// Drag & Drop — файл завис над зоной
function onDragOver(e) {
  e.preventDefault();
  document.getElementById('drop-zone').classList.add('drag-over');
}

// Drag & Drop — файл покинул зону
function onDragLeave() {
  document.getElementById('drop-zone').classList.remove('drag-over');
}

// Drag & Drop — файл брошен
function onDrop(e) {
  e.preventDefault();
  document.getElementById('drop-zone').classList.remove('drag-over');
  handleFiles(Array.from(e.dataTransfer.files));
}

// Обработка выбранных файлов
function handleFiles(newFiles) {
  // Берём только первые 3 файла суммарно
  const combined = [...S.files, ...newFiles].slice(0, 3);
  S.files = combined;
  renderPreviews();
}

// Отрисовка превью выбранных файлов
function renderPreviews() {
  const area = document.getElementById('preview-area');
  const btn  = document.getElementById('upload-btn');

  if (S.files.length === 0) {
    area.classList.add('hidden');
    btn.style.display = 'none';
    return;
  }

  area.classList.remove('hidden');
  area.innerHTML = '';

  S.files.forEach((file, index) => {
    const item = document.createElement('div');
    item.className = 'preview-item';

    const img = document.createElement('img');
    img.src = URL.createObjectURL(file);
    img.alt = file.name;

    // Кнопка удаления файла из списка
    const removeBtn = document.createElement('button');
    removeBtn.className = 'preview-remove';
    removeBtn.innerHTML = '×';
    removeBtn.title = 'Убрать';
    removeBtn.onclick = (e) => {
      e.stopPropagation();
      S.files.splice(index, 1);
      renderPreviews();
    };

    item.appendChild(img);
    item.appendChild(removeBtn);
    area.appendChild(item);
  });

  btn.style.display = 'block';
  hideMsg('upload-msg');
}

// Отправка файлов на сервер
async function upload() {
  if (S.files.length === 0) {
    return showMsg('upload-msg', 'Выбери хотя бы одно фото', 'err');
  }

  const fd = new FormData();
  S.files.forEach(f => fd.append('files', f));

  const btn = document.getElementById('upload-btn');
  btn.disabled = true;
  document.getElementById('upload-btn-text').textContent = 'Отправляем...';
  showMsg('upload-msg', 'Загружаем файлы...', 'info');

  try {
    // POST /api/v1/images/upload — отправляем файлы
    const data = await apiRequest('/api/v1/images/upload', {
      method: 'POST',
      body: fd,
    });

    // Очищаем форму
    S.files = [];
    renderPreviews();
    document.getElementById('fileInput').value = '';
    hideMsg('upload-msg');

    // Запускаем опрос статуса задачи
    startPolling(data.task_id, data.image_count);

  } catch (e) {
    showMsg('upload-msg', e.message, 'err');
  } finally {
    btn.disabled = false;
    document.getElementById('upload-btn-text').textContent = 'Обработать';
  }
}

// ── ОПРОС СТАТУСА ЗАДАЧИ ──────────────────────────────────────
// После загрузки файлов бэкенд обрабатывает их нейросетью асинхронно.
// Мы каждые 2 секунды спрашиваем: "готово?" — это и называется polling.

function startPolling(taskId, imageCount) {
  clearInterval(S.pollTimer);

  const block = document.getElementById('task-block');
  block.classList.remove('hidden');

  // Показываем короткий ID задачи
  document.getElementById('task-id-label').textContent = taskId.slice(0, 8) + '…';

  const dot  = document.querySelector('#task-status-bar .status-dot');
  const text = document.getElementById('task-msg-text');
  const list = document.getElementById('results-list');

  dot.className  = 'status-dot processing';
  text.textContent = 'Обрабатывается...';
  list.innerHTML = '';

  S.pollTimer = setInterval(async () => {
    try {
      // GET /api/v1/images/status/{task_id}
      const data = await apiRequest('/api/v1/images/status/' + taskId);

      if (data.status === 'done') {
        clearInterval(S.pollTimer);
        dot.className    = 'status-dot done';
        text.textContent = 'Готово!';
        renderDownloadLinks(list, taskId, imageCount);

      } else if (data.status === 'failed') {
        clearInterval(S.pollTimer);
        dot.className    = 'status-dot failed';
        text.textContent = 'Ошибка: ' + (data.error_message || 'неизвестная');
      }

    } catch (e) {
      clearInterval(S.pollTimer);
      dot.className    = 'status-dot failed';
      text.textContent = 'Ошибка запроса: ' + e.message;
    }
  }, 2000);
}

// Создаём ссылки для скачивания готовых файлов
function renderDownloadLinks(container, taskId, imageCount) {
  container.innerHTML = '';
  for (let i = 0; i < imageCount; i++) {
    const item = document.createElement('div');
    item.className = 'result-item';

    const name = document.createElement('span');
    name.className = 'result-name';
    name.textContent = 'Фото ' + (i + 1);

    // GET /api/v1/images/download/{task_id}/{index}
    const link = document.createElement('a');
    link.href     = API + '/api/v1/images/download/' + taskId + '/' + i;
    link.download = 'restored_' + (i + 1) + '.jpg';
    link.className = 'result-download';
    link.innerHTML = '↓ Скачать';

    item.appendChild(name);
    item.appendChild(link);
    container.appendChild(item);
  }
}

// ── ИСТОРИЯ ЗАДАЧ ─────────────────────────────────────────────
async function loadHistory() {
  const list = document.getElementById('history-list');
  list.innerHTML = '<div class="empty-state"><div class="empty-icon">⏳</div>Загружаем...</div>';
  hideMsg('history-msg');

  try {
    // GET /api/v1/images/history
    const data = await apiRequest('/api/v1/images/history');
    renderHistory(data.tasks || []);
  } catch (e) {
    showMsg('history-msg', e.message, 'err');
    list.innerHTML = '';
  }
}

// Отрисовка списка задач из истории
function renderHistory(tasks) {
  const list = document.getElementById('history-list');

  if (tasks.length === 0) {
    list.innerHTML = '<div class="empty-state"><div class="empty-icon">📂</div>Задач пока нет</div>';
    return;
  }

  list.innerHTML = '';

  tasks.forEach(t => {
    const item = document.createElement('div');
    item.className = 'history-item';

    // Форматируем дату
    const date = new Date(t.created_at).toLocaleString('ru', {
      day: '2-digit', month: '2-digit', year: 'numeric',
      hour: '2-digit', minute: '2-digit',
    });

    // Бейдж статуса
    const statusLabels = {
      done:       'Готово',
      processing: 'Обработка',
      pending:    'Ожидание',
      failed:     'Ошибка',
    };
    const statusLabel = statusLabels[t.status] || t.status;

    item.innerHTML = `
      <div class="history-item-head">
        <span class="history-task-id">${t.task_id.slice(0, 8)}…</span>
        <span class="badge ${t.status}">${statusLabel}</span>
      </div>
      <div class="history-meta">
        <span>📷 ${t.image_count} фото</span>
        <span>🕐 ${date}</span>
      </div>
      <div class="history-downloads" id="hist-dl-${t.task_id}"></div>
    `;

    // Если задача завершена — добавляем ссылки на скачивание
    if (t.status === 'done') {
      const dlContainer = item.querySelector('#hist-dl-' + t.task_id);
      renderDownloadLinks(dlContainer, t.task_id, t.image_count);
    }

    list.appendChild(item);
  });
}
// src/js/ui.js
function showToast(message, type = 'error') {
    let toast = document.getElementById('toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toast';
        toast.className = 'toast';
        document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.className = `toast ${type} show`;
    clearTimeout(showToast._t);
    showToast._t = setTimeout(() => toast.classList.remove('show'), 3500);
}

function requireAuth() {
    if (!localStorage.getItem('access_token')) {
        window.location.href = 'login-page.html';
    }
}

function formatDate(iso) {
    if (!iso) return '—';
    const d = new Date(iso);
    return d.toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' });
}

function statusLabel(status) {
    const map = {
        draft: 'Черновик', published: 'Опубликовано',
        cancelled: 'Отменено', completed: 'Завершено',
        active: 'Активна', attended: 'Посещено',
        waiting: 'Ожидает', notified: 'Уведомлён',
        converted: 'Преобразовано', expired: 'Истекло',
        pending: 'Ожидает отправки', sent: 'Отправлено', failed: 'Ошибка',
    };
    return map[status] || status;
}

async function confirmAction(text) {
    return window.confirm(text);
}

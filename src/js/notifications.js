// src/js/notifications.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const box = document.getElementById('notifications');
    try {
        const data = await api.listNotifications();
        if (!data.items.length) { box.innerHTML = '<p class="alt-auth">Уведомлений нет.</p>'; return; }
        box.innerHTML = data.items.map(n => `
            <div style="border:1px solid var(--border); border-radius:10px; padding:12px; margin-bottom:8px;">
                <strong>${n.type}</strong> · ${statusLabel(n.status)}<br/>
                <span style="color:var(--muted); font-size:13px;">${formatDate(n.sent_at) || '—'}</span>
                ${n.error_message ? `<p style="color:var(--error); font-size:12px;">${n.error_message}</p>` : ''}
            </div>
        `).join('');
    } catch (err) {
        box.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не удалось загрузить'}</p>`;
    }
});

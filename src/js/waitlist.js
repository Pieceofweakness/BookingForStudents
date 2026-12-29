// src/js/waitlist.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const box = document.getElementById('waitlist');

    async function load() {
        try {
            const data = await api.listWaitlist();
            if (!data.items.length) { box.innerHTML = '<p class="alt-auth">Очередей нет.</p>'; return; }
            box.innerHTML = data.items.map(w => `
                <div style="border:1px solid var(--border); border-radius:10px; padding:14px; margin-bottom:10px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;">
                        <div>
                            <strong>Слот ${w.slot_id}</strong> · позиция ${w.position}<br/>
                            <span style="color:var(--muted); font-size:13px;">${statusLabel(w.status)} · ${formatDate(w.created_at)}</span>
                        </div>
                        ${w.status === 'waiting' ? `<button class="btn-primary" style="width:auto; padding:8px 14px;" data-id="${w.id}">Выйти</button>` : ''}
                    </div>
                </div>
            `).join('');
            box.querySelectorAll('button[data-id]').forEach(btn => {
                btn.onclick = async () => {
                    if (!await confirmAction('Выйти из очереди?')) return;
                    try {
                        await api.leaveWaitlist(btn.dataset.id);
                        showToast('Вы вышли из очереди', 'success');
                        load();
                    } catch (err) {
                        showToast(err.detail || 'Ошибка', 'error');
                    }
                };
            });
        } catch (err) {
            box.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не удалось загрузить'}</p>`;
        }
    }
    load();
});

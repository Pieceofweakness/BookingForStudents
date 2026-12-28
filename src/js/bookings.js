// src/js/bookings.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const box = document.getElementById('bookings');

    async function load() {
        box.textContent = 'Загрузка...';
        try {
            const data = await api.listMyBookings();
            if (!data.items.length) { box.innerHTML = '<p class="alt-auth">Записей нет.</p>'; return; }
            box.innerHTML = data.items.map(b => `
                <div style="border:1px solid var(--border); border-radius:10px; padding:14px; margin-bottom:10px;">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap;">
                        <div>
                            <strong>Запись #${b.id}</strong> · слот ${b.slot_id}<br/>
                            <span style="color:var(--muted); font-size:13px;">${formatDate(b.created_at)} · ${statusLabel(b.status)}</span>
                        </div>
                        ${b.status === 'active' ? `<button class="btn-primary" style="width:auto; padding:8px 14px;" data-id="${b.id}">Отменить</button>` : ''}
                    </div>
                </div>
            `).join('');
            box.querySelectorAll('button[data-id]').forEach(btn => {
                btn.onclick = async () => {
                    if (!await confirmAction('Отменить запись?')) return;
                    btn.disabled = true;
                    try {
                        await api.cancelBooking(btn.dataset.id, null);
                        showToast('Запись отменена', 'success');
                        load();
                    } catch (err) {
                        showToast(err.detail || 'Ошибка отмены', 'error');
                        btn.disabled = false;
                    }
                };
            });
        } catch (err) {
            box.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не удалось загрузить'}</p>`;
        }
    }
    load();
});

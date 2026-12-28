// src/js/participants.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const id = new URLSearchParams(location.search).get('id');
    const box = document.getElementById('participants');

    async function load() {
        try {
            const data = await api.slotBookings(id);
            if (!data.items.length) { box.innerHTML = '<p class="alt-auth">Участников нет.</p>'; return; }
            box.innerHTML = data.items.map(b => `
                <div style="border:1px solid var(--border); border-radius:10px; padding:12px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center; gap:10px;">
                    <div>Запись #${b.id} · студент ${b.student_id} · ${statusLabel(b.status)}</div>
                    ${b.status === 'active' ? `<button class="btn-primary" style="width:auto; padding:8px 12px;" data-attend="${b.id}">Отметить посещение</button>` : ''}
                </div>
            `).join('');
            box.querySelectorAll('[data-attend]').forEach(btn => btn.onclick = async () => {
                try { await api.attendBooking(btn.dataset.attend); showToast('Посещение отмечено', 'success'); load(); }
                catch (err) { showToast(err.detail || 'Ошибка', 'error'); }
            });
        } catch (err) {
            box.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не удалось загрузить'}</p>`;
        }
    }
    load();
});

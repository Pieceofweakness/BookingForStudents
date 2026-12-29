// src/js/teacher.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const box = document.getElementById('slots');
    document.getElementById('logoutLink').onclick = async (e) => {
        e.preventDefault();
        try { await api.logout(); } catch {}
        clearSession();
        window.location.href = 'login-page.html';
    };

    async function load() {
        try {
            const data = await api.listSlots({});
            if (!data.items.length) { box.innerHTML = '<p class="alt-auth">Мероприятий нет.</p>'; return; }
            box.innerHTML = data.items.map(s => `
                <div style="border:1px solid var(--border); border-radius:10px; padding:14px; margin-bottom:10px;">
                    <div style="display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap;">
                        <div>
                            <strong>${s.title}</strong><br/>
                            <span style="color:var(--muted); font-size:13px;">${formatDate(s.starts_at)} · ${statusLabel(s.status)} · ${s.occupied}/${s.capacity}</span>
                        </div>
                        <div style="display:flex; gap:8px; flex-wrap:wrap;">
                            ${s.status === 'draft' ? `<button class="btn-primary" style="width:auto; padding:8px 12px;" data-publish="${s.id}">Опубликовать</button>` : ''}
                            ${s.status === 'published' ? `<button class="btn-primary" style="width:auto; padding:8px 12px;" data-cancel="${s.id}">Отменить</button>` : ''}
                            <a class="btn-primary" style="width:auto; padding:8px 12px; text-decoration:none; color:#fff;"
                               href="slot-participants.html?id=${s.id}">Участники</a>
                            <a class="btn-primary" style="width:auto; padding:8px 12px; text-decoration:none; color:#fff;"
                               href="slot-waitlist.html?id=${s.id}">Очередь</a>
                        </div>
                    </div>
                </div>
            `).join('');
            box.querySelectorAll('[data-publish]').forEach(b => b.onclick = async () => {
                try { await api.publishSlot(b.dataset.publish); showToast('Опубликовано', 'success'); load(); }
                catch (err) { showToast(err.detail || 'Ошибка', 'error'); }
            });
            box.querySelectorAll('[data-cancel]').forEach(b => b.onclick = async () => {
                if (!await confirmAction('Отменить мероприятие?')) return;
                try { await api.cancelSlot(b.dataset.cancel); showToast('Отменено', 'success'); load(); }
                catch (err) { showToast(err.detail || 'Ошибка', 'error'); }
            });
        } catch (err) {
            box.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не удалось загрузить'}</p>`;
        }
    }
    load();
});

// src/js/slots.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const list = document.getElementById('slotsList');
    const from = document.getElementById('from');
    const to = document.getElementById('to');
    const format = document.getElementById('format');
    const apply = document.getElementById('applyFilters');
    const logoutLink = document.getElementById('logoutLink');

    logoutLink.addEventListener('click', async (e) => {
        e.preventDefault();
        try { await api.logout(); } catch {}
        clearSession();
        window.location.href = 'login-page.html';
    });

    async function load() {
        list.textContent = 'Загрузка...';
        const params = { status: 'published' };
        if (from.value) params.from = new Date(from.value).toISOString();
        if (to.value) params.to = new Date(to.value).toISOString();
        if (format.value) params.format = format.value;
        try {
            const data = await api.listSlots(params);
            if (!data.items.length) {
                list.innerHTML = '<p class="alt-auth">Мероприятий пока нет.</p>';
                return;
            }
            list.innerHTML = data.items.map(s => `
                <div style="border:1px solid var(--border); border-radius:10px; padding:14px; margin-bottom:12px;">
                    <div style="display:flex; justify-content:space-between; gap:12px; flex-wrap:wrap;">
                        <div>
                            <h3 style="font-size:16px;">${s.title}</h3>
                            <p style="color:var(--muted); font-size:13px; margin-top:4px;">
                                ${formatDate(s.starts_at)} — ${formatDate(s.ends_at)}<br/>
                                ${s.format} · ${s.location || '—'} · свободно: ${s.available} из ${s.capacity}
                            </p>
                        </div>
                        <a class="btn-primary" style="width:auto; padding:10px 16px; text-align:center; text-decoration:none; color:#fff;"
                           href="slot-detail.html?id=${s.id}">Подробнее</a>
                    </div>
                </div>
            `).join('');
        } catch (err) {
            list.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не удалось загрузить'}</p>`;
        }
    }

    apply.addEventListener('click', load);
    load();
});

// src/js/admin.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const box = document.getElementById('users');
    const role = document.getElementById('roleFilter');
    document.getElementById('apply').onclick = load;
    document.getElementById('logoutLink').onclick = async (e) => {
        e.preventDefault();
        try { await api.logout(); } catch {}
        clearSession();
        window.location.href = 'login-page.html';
    };

    async function load() {
        try {
            const params = {};
            if (role.value) params.role = role.value;
            const data = await api.listUsers(params);
            if (!data.items.length) { box.innerHTML = '<p class="alt-auth">Пользователей нет.</p>'; return; }
            box.innerHTML = data.items.map(u => `
                <div style="border:1px solid var(--border); border-radius:10px; padding:12px; margin-bottom:8px; display:flex; justify-content:space-between; align-items:center; gap:10px;">
                    <div>
                        <strong>${u.full_name}</strong> · ${u.email}<br/>
                        <span style="color:var(--muted); font-size:13px;">${u.role} · ${u.is_active ? 'активен' : 'заблокирован'}</span>
                    </div>
                    ${u.is_active ? `<button class="btn-primary" style="width:auto; padding:8px 12px;" data-deactivate="${u.id}">Деактивировать</button>` : ''}
                </div>
            `).join('');
            box.querySelectorAll('[data-deactivate]').forEach(btn => btn.onclick = async () => {
                if (!await confirmAction('Деактивировать пользователя?')) return;
                try { await api.deactivateUser(btn.dataset.deactivate); showToast('Пользователь деактивирован', 'success'); load(); }
                catch (err) { showToast(err.detail || 'Ошибка', 'error'); }
            });
        } catch (err) {
            box.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не удалось загрузить'}</p>`;
        }
    }
    load();
});

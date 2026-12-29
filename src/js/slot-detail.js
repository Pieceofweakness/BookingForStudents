// src/js/slot-detail.js
document.addEventListener('DOMContentLoaded', async () => {
    requireAuth();
    const id = new URLSearchParams(location.search).get('id');
    const content = document.getElementById('slotContent');
    const actions = document.getElementById('actions');
    const user = getUser();

    async function load() {
        try {
            const s = await api.getSlot(id);
            content.innerHTML = `
                <h2 style="font-size:18px;">${s.title}</h2>
                <p style="color:var(--muted); margin-top:6px;">${s.description || ''}</p>
                <p style="margin-top:10px;">${formatDate(s.starts_at)} — ${formatDate(s.ends_at)}</p>
                <p>Формат: ${s.format} · Место: ${s.location || '—'}</p>
                <p>Свободно: ${s.available} из ${s.capacity}</p>
                <p>Статус: ${statusLabel(s.status)}</p>
            `;
            actions.innerHTML = '';
            if (user?.role === 'student' && s.status === 'published') {
                if (s.available > 0) {
                    const btn = document.createElement('button');
                    btn.className = 'btn-primary';
                    btn.textContent = 'Записаться';
                    btn.onclick = () => book(s.id, btn);
                    actions.appendChild(btn);
                } else {
                    const btn = document.createElement('button');
                    btn.className = 'btn-primary';
                    btn.textContent = 'Встать в лист ожидания';
                    btn.onclick = () => joinWaitlist(s.id, btn);
                    actions.appendChild(btn);
                }
            }
        } catch (err) {
            content.innerHTML = `<p style="color:var(--error)">${err.detail || 'Не найдено'}</p>`;
        }
    }

    async function book(slotId, btn) {
        btn.disabled = true;
        try {
            await api.createBooking(slotId);
            showToast('Вы записаны!', 'success');
            setTimeout(() => window.location.href = 'my-bookings.html', 700);
        } catch (err) {
            if (err.status === 422) {
                showToast('Свободных мест нет. Можно встать в лист ожидания.', 'error');
                const wbtn = document.createElement('button');
                wbtn.className = 'btn-primary';
                wbtn.style.marginTop = '8px';
                wbtn.textContent = 'Встать в лист ожидания';
                wbtn.onclick = () => joinWaitlist(slotId, wbtn);
                actions.appendChild(wbtn);
            } else {
                showToast(err.detail || 'Ошибка записи', 'error');
            }
            btn.disabled = false;
        }
    }

    async function joinWaitlist(slotId, btn) {
        btn.disabled = true;
        try {
            await api.joinWaitlist(slotId);
            showToast('Вы в листе ожидания', 'success');
            setTimeout(() => window.location.href = 'waitlist.html', 700);
        } catch (err) {
            showToast(err.detail || 'Ошибка', 'error');
            btn.disabled = false;
        }
    }

    load();
});

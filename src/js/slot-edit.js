// src/js/slot-edit.js
document.addEventListener('DOMContentLoaded', () => {
    requireAuth();
    const form = document.getElementById('slotForm');
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const payload = {
            title: form.title.value.trim(),
            description: form.description.value || null,
            starts_at: new Date(form.starts_at.value).toISOString(),
            ends_at: new Date(form.ends_at.value).toISOString(),
            location: form.location.value || null,
            format: form.format.value,
            online_url: form.online_url.value || null,
            capacity: Number(form.capacity.value),
            is_recurring: false,
            recurrence_rule: null,
        };
        try {
            await api.createSlot(payload);
            showToast('Черновик создан', 'success');
            setTimeout(() => window.location.href = 'teacher-slots.html', 700);
        } catch (err) {
            const msg = err.errors?.length ? err.errors.map(e => e.message).join('; ') : err.detail;
            showToast(msg || 'Ошибка', 'error');
        }
    });
});

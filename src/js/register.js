// src/js/register.js
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('registerForm');
    if (!form) return;
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = form.email.value.trim();
        const password = form.password.value;
        const full_name = form.full_name.value.trim();
        try {
            await api.register({ email, password, full_name });
            showToast('Регистрация успешна. Войдите.', 'success');
            setTimeout(() => window.location.href = 'login-page.html', 800);
        } catch (err) {
            showToast(err.detail || 'Ошибка регистрации', 'error');
        }
    });
});

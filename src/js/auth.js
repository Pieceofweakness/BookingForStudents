// src/js/auth.js
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('loginForm');
    if (!form) return;

    const emailInput = document.getElementById('email');
    const passwordInput = document.getElementById('password');
    const emailError = document.getElementById('emailError');
    const passwordError = document.getElementById('passwordError');
    const submitBtn = document.getElementById('submitBtn');
    const togglePass = document.getElementById('togglePass');

    if (togglePass) {
        togglePass.addEventListener('click', () => {
            const isPass = passwordInput.type === 'password';
            passwordInput.type = isPass ? 'text' : 'password';
            togglePass.textContent = isPass ? '🙈' : '👁';
        });
    }

    function validateEmail(v) {
        return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim());
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = emailInput.value.trim();
        const password = passwordInput.value;

        let valid = true;
        if (!validateEmail(email)) {
            emailInput.classList.add('invalid'); emailError.classList.add('visible'); valid = false;
        } else { emailInput.classList.remove('invalid'); emailError.classList.remove('visible'); }
        if (password.length < 8) {
            passwordInput.classList.add('invalid'); passwordError.classList.add('visible'); valid = false;
        } else { passwordInput.classList.remove('invalid'); passwordError.classList.remove('visible'); }
        if (!valid) return showToast('Проверьте отмеченные поля', 'error');

        submitBtn.disabled = true;
        submitBtn.textContent = 'Вход...';
        try {
            const data = await api.login(email, password);
            saveSession(data);
            showToast('Добро пожаловать!', 'success');
            setTimeout(() => {
                const role = data.user.role;
                if (role === 'teacher') window.location.href = 'teacher-slots.html';
                else if (role === 'admin') window.location.href = 'admin-users.html';
                else window.location.href = 'slots.html';
            }, 600);
        } catch (err) {
            showToast(err.detail || 'Неверный логин или пароль', 'error');
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = 'Войти';
        }
    });
});

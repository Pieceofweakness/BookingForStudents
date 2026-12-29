// src/js/api.js
const API_BASE = '/api/v1';

function getToken() {
    return localStorage.getItem('access_token');
}

function getRefresh() {
    return localStorage.getItem('refresh_token');
}

function getUser() {
    try { return JSON.parse(localStorage.getItem('user') || 'null'); }
    catch { return null; }
}

function saveSession(data) {
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('refresh_token', data.refresh_token);
    localStorage.setItem('user', JSON.stringify(data.user));
}

function clearSession() {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');
}

function uuid() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
        const r = Math.random() * 16 | 0;
        const v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
    });
}

// Разбор RFC 9457 Problem Details
async function parseProblem(res) {
    let body = null;
    try { body = await res.json(); } catch {}
    const problem = body || {};
    const detail = problem.detail || problem.title || `Ошибка ${res.status}`;
    return {
        status: res.status,
        title: problem.title || '',
        detail,
        errors: problem.errors || [],
        raw: problem,
    };
}

async function tryRefresh() {
    const refresh = getRefresh();
    if (!refresh) return false;
    const res = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refresh }),
    });
    if (!res.ok) { clearSession(); return false; }
    const data = await res.json();
    saveSession(data);
    return true;
}

// Универсальный запрос
async function apiFetch(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (options.body && !headers['Content-Type']) {
        headers['Content-Type'] = 'application/json';
    }
    if (options.auth !== false) {
        const token = getToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;
    }
    const res = await fetch(`${API_BASE}${path}`, { ...options, headers });

    if (res.status === 401 && options.auth !== false) {
        const ok = await tryRefresh();
        if (ok) {
            // повторяем запрос один раз с новым токеном
            headers['Authorization'] = `Bearer ${getToken()}`;
            const retry = await fetch(`${API_BASE}${path}`, { ...options, headers });
            if (retry.ok) return retry;
            throw await parseProblem(retry);
        }
        clearSession();
        window.location.href = 'login-page.html';
        throw await parseProblem(res);
    }

    if (!res.ok) throw await parseProblem(res);
    if (res.status === 204) return null;
    return res.json();
}

// Удобные обёртки
const api = {
    // Auth
    login: (email, password) => apiFetch('/auth/login', {
        method: 'POST', auth: false,
        body: JSON.stringify({ email, password }),
    }),
    register: (payload) => apiFetch('/users', {
        method: 'POST', auth: false,
        headers: { 'Idempotency-Key': `register-${uuid()}` },
        body: JSON.stringify(payload),
    }),
    logout: () => apiFetch('/auth/logout', { method: 'POST' }),
    me: () => apiFetch('/auth/me'),

    // Slots
    listSlots: (params = {}) => {
        const q = new URLSearchParams(params).toString();
        return apiFetch(`/slots${q ? '?' + q : ''}`);
    },
    getSlot: (id) => apiFetch(`/slots/${id}`),
    createSlot: (payload) => apiFetch('/slots', {
        method: 'POST',
        headers: { 'Idempotency-Key': `slot-${uuid()}` },
        body: JSON.stringify(payload),
    }),
    updateSlot: (id, payload) => apiFetch(`/slots/${id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/merge-patch+json' },
        body: JSON.stringify(payload),
    }),
    deleteSlot: (id) => apiFetch(`/slots/${id}`, { method: 'DELETE' }),
    publishSlot: (id) => apiFetch(`/slots/${id}/publish`, { method: 'POST' }),
    cancelSlot: (id) => apiFetch(`/slots/${id}/cancel`, { method: 'POST' }),
    completeSlot: (id) => apiFetch(`/slots/${id}/complete`, { method: 'POST' }),

    // Bookings
    listMyBookings: (params = {}) => {
        const q = new URLSearchParams(params).toString();
        return apiFetch(`/bookings${q ? '?' + q : ''}`);
    },
    createBooking: (slotId) => apiFetch('/bookings', {
        method: 'POST',
        headers: { 'Idempotency-Key': `booking-${slotId}-${uuid()}` },
        body: JSON.stringify({ slot_id: slotId }),
    }),
    cancelBooking: (id, reason) => apiFetch(`/bookings/${id}/cancel`, {
        method: 'POST',
        body: JSON.stringify({ cancel_reason: reason || null }),
    }),
    attendBooking: (id) => apiFetch(`/bookings/${id}/attend`, { method: 'POST' }),

    // Waitlist
    listWaitlist: (params = {}) => {
        const q = new URLSearchParams(params).toString();
        return apiFetch(`/waitlist${q ? '?' + q : ''}`);
    },
    joinWaitlist: (slotId) => apiFetch('/waitlist', {
        method: 'POST',
        headers: { 'Idempotency-Key': `waitlist-${slotId}-${uuid()}` },
        body: JSON.stringify({ slot_id: slotId }),
    }),
    leaveWaitlist: (id) => apiFetch(`/waitlist/${id}`, { method: 'DELETE' }),
    slotWaitlist: (slotId) => apiFetch(`/slots/${slotId}/waitlist`),

    // Notifications
    listNotifications: (params = {}) => {
        const q = new URLSearchParams(params).toString();
        return apiFetch(`/notifications${q ? '?' + q : ''}`);
    },

    // Teacher
    slotBookings: (slotId) => apiFetch(`/slots/${slotId}/bookings`),

    // Admin
    listUsers: (params = {}) => {
        const q = new URLSearchParams(params).toString();
        return apiFetch(`/users${q ? '?' + q : ''}`);
    },
    deactivateUser: (id) => apiFetch(`/users/${id}/deactivate`, { method: 'POST' }),
};

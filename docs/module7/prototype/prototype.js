const formatLabels = {
    offline: 'Очно',
    online: 'Онлайн',
    hybrid: 'Гибрид'
};

const statusLabels = {
    draft: 'Черновик',
    published: 'Опубликовано',
    cancelled: 'Отменено',
    completed: 'Завершено',
    active: 'Активна',
    attended: 'Посещение отмечено',
    waiting: 'Ожидает места',
    notified: 'Место освободилось',
    converted: 'Запись создана',
    expired: 'Ожидание завершено'
};

const slots = [
    {
        id: 101,
        teacher_id: 1,
        title: 'Консультация по базам данных',
        description: 'Разберём нормализацию, связи между таблицами и подготовку к лабораторной работе.',
        starts_at: '2027-01-15T15:00:00+07:00',
        ends_at: '2027-01-15T16:00:00+07:00',
        location: 'Аудитория 301',
        format: 'offline',
        online_url: null,
        capacity: 12,
        is_recurring: false,
        recurrence_rule: null,
        status: 'published',
        occupied: 8,
        available: 4
    },
    {
        id: 102,
        teacher_id: 1,
        title: 'Подготовка к экзамену по алгоритмам',
        description: 'Ответы на вопросы и разбор типовых задач.',
        starts_at: '2027-01-16T17:30:00+07:00',
        ends_at: '2027-01-16T19:00:00+07:00',
        location: null,
        format: 'online',
        online_url: 'https://university.example/meeting/102',
        capacity: 12,
        is_recurring: false,
        recurrence_rule: null,
        status: 'published',
        occupied: 12,
        available: 0
    },
    {
        id: 103,
        teacher_id: 2,
        title: 'Введение в научное письмо',
        description: 'Структура исследовательского текста, постановка задачи и работа с источниками.',
        starts_at: '2027-01-18T12:00:00+07:00',
        ends_at: '2027-01-18T13:30:00+07:00',
        location: 'Аудитория 214',
        format: 'hybrid',
        online_url: 'https://university.example/meeting/103',
        capacity: 20,
        is_recurring: false,
        recurrence_rule: null,
        status: 'published',
        occupied: 19,
        available: 1
    }
];

const bookings = [];
const waitlistEntries = [
    {
        id: 501,
        slot_id: 102,
        student_id: 5,
        position: 1,
        status: 'waiting',
        created_at: '2026-12-20T10:00:00+07:00'
    }
];

const participantsBySlot = {
    101: [
        { id: 701, student: 'Илья Соколов', status: 'active' },
        { id: 702, student: 'Мария Ким', status: 'active' },
        { id: 703, student: 'Данил Волков', status: 'active' }
    ]
};

let activeSlotId = null;
let pendingAction = null;
let nextBookingId = 801;
let nextWaitlistId = 901;
let nextSlotId = 200;
let toastTimeout = null;

const screenLabels = {
    schedule: 'Расписание',
    bookings: 'Мои записи',
    waitlist: 'Лист ожидания',
    'teacher-slots': 'Кабинет преподавателя',
    'slot-form': 'Создание мероприятия',
    detail: 'Карточка мероприятия',
    participants: 'Участники мероприятия',
    'teacher-waitlist': 'Очередь мероприятия'
};

function escapeHtml(value) {
    return String(value ?? '').replace(/[&<>"']/g, (character) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;'
    })[character]);
}

function formatDate(value) {
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return 'Дата не указана';
    return new Intl.DateTimeFormat('ru-RU', {
        day: 'numeric',
        month: 'long',
        year: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    }).format(date);
}

function getSlot(slotId) {
    return slots.find((slot) => slot.id === Number(slotId));
}

function showToast(message, isError = false) {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.classList.toggle('toast-error', isError);
    toast.classList.add('visible');
    window.clearTimeout(toastTimeout);
    toastTimeout = window.setTimeout(() => toast.classList.remove('visible'), 3500);
}

function openView(viewName) {
    document.querySelectorAll('[data-screen]').forEach((screen) => {
        screen.hidden = screen.dataset.screen !== viewName;
    });
    document.querySelectorAll('.nav-link').forEach((link) => {
        if (link.dataset.view === viewName) {
            link.setAttribute('aria-current', 'page');
        } else {
            link.removeAttribute('aria-current');
        }
    });
    document.title = `${screenLabels[viewName] || 'BookingForStudents'} — прототип`;

    if (viewName === 'schedule') renderSlots();
    if (viewName === 'detail') renderDetail();
    if (viewName === 'bookings') renderBookings();
    if (viewName === 'waitlist') renderWaitlist();
    if (viewName === 'teacher-slots') renderTeacherSlots();
    if (viewName === 'participants') renderParticipants();
    if (viewName === 'teacher-waitlist') renderTeacherWaitlist();

    window.scrollTo({ top: 0, behavior: 'smooth' });
}

function renderSlots() {
    const filters = new FormData(document.getElementById('slotFilters'));
    const from = filters.get('from');
    const to = filters.get('to');
    const format = filters.get('format');
    const visibleSlots = slots.filter((slot) => {
        if (slot.status !== 'published') return false;
        if (format && slot.format !== format) return false;
        if (from && new Date(slot.starts_at) < new Date(from)) return false;
        if (to && new Date(slot.starts_at) > new Date(to)) return false;
        return true;
    });

    document.getElementById('slotCount').textContent = `Найдено: ${visibleSlots.length}`;
    document.getElementById('emptySlots').hidden = visibleSlots.length > 0;
    document.getElementById('slotList').innerHTML = visibleSlots.map((slot) => `
        <article class="event-card">
            <div class="event-card-top">
                <span class="format-tag">${formatLabels[slot.format]}</span>
                <span class="status-tag status-published">${statusLabels[slot.status]}</span>
            </div>
            <h3>${escapeHtml(slot.title)}</h3>
            <p>${escapeHtml(formatDate(slot.starts_at))}</p>
            <p>${escapeHtml(slot.location || (slot.format === 'online' ? 'Онлайн' : 'Место уточняется'))}</p>
            <p class="event-description">${escapeHtml(slot.description)}</p>
            <div class="card-footer">
                <span class="availability ${slot.available === 0 ? 'full' : ''}">
                    ${slot.available === 0 ? 'Свободных мест нет' : `Свободно мест: ${slot.available}`}
                </span>
                <button class="button button-primary button-small" type="button" data-action="details" data-slot-id="${slot.id}">
                    Подробнее
                </button>
            </div>
        </article>
    `).join('');
}

function renderDetail() {
    const slot = getSlot(activeSlotId);
    const container = document.getElementById('slotDetail');
    if (!slot) {
        container.innerHTML = '<p class="empty-state">Мероприятие не найдено. Вернитесь к расписанию.</p>';
        return;
    }

    const alreadyBooked = bookings.some((booking) =>
        booking.slot_id === slot.id && booking.status === 'active');
    const inWaitlist = waitlistEntries.some((entry) =>
        entry.slot_id === slot.id && entry.student_id === 1 && entry.status === 'waiting');
    let actionMarkup = '';

    if (slot.available > 0 && !alreadyBooked) {
        actionMarkup = `<button class="button button-primary" type="button" data-action="book" data-slot-id="${slot.id}">Записаться</button>`;
    } else if (slot.available === 0 && !alreadyBooked && !inWaitlist) {
        actionMarkup = `<button class="button button-primary" type="button" data-action="join-waitlist" data-slot-id="${slot.id}">Встать в лист ожидания</button>`;
    } else if (inWaitlist) {
        actionMarkup = '<span class="status-tag status-waiting">Вы в листе ожидания</span>';
    } else if (alreadyBooked) {
        actionMarkup = '<span class="status-tag status-active">Вы записаны</span>';
    }

    container.innerHTML = `
        <article class="detail-card">
            <div class="detail-top">
                <span class="format-tag">${formatLabels[slot.format]}</span>
                <span class="status-tag status-${slot.status}">${statusLabels[slot.status]}</span>
            </div>
            <h1>${escapeHtml(slot.title)}</h1>
            <p class="detail-description">${escapeHtml(slot.description || 'Описание не добавлено.')}</p>
            <dl class="detail-facts">
                <div><dt>Начало</dt><dd>${escapeHtml(formatDate(slot.starts_at))}</dd></div>
                <div><dt>Окончание</dt><dd>${escapeHtml(formatDate(slot.ends_at))}</dd></div>
                <div><dt>Место</dt><dd>${escapeHtml(slot.location || (slot.format === 'online' ? 'Онлайн' : 'Не указано'))}</dd></div>
                <div><dt>Свободные места</dt><dd>${slot.available} из ${slot.capacity}</dd></div>
            </dl>
            <p class="api-hint"><code>GET /api/v1/slots/${slot.id}</code> · запись: <code>POST /api/v1/bookings</code> с <code>{"slot_id": ${slot.id}}</code></p>
            <div class="detail-actions">
                ${actionMarkup}
                <button class="button button-secondary" type="button" data-view="schedule">Назад к расписанию</button>
            </div>
        </article>
    `;
}

function renderBookings() {
    const activeBookings = bookings.filter((booking) => booking.student_id === 1);
    document.getElementById('emptyBookings').hidden = activeBookings.length > 0;
    document.getElementById('bookingList').innerHTML = activeBookings.map((booking) => {
        const slot = getSlot(booking.slot_id);
        if (!slot) return '';
        return `
            <article class="list-card">
                <div class="list-card-top">
                    <h3>${escapeHtml(slot.title)}</h3>
                    <span class="status-tag status-${booking.status}">${statusLabels[booking.status]}</span>
                </div>
                <p>${escapeHtml(formatDate(slot.starts_at))} · ${escapeHtml(slot.location || formatLabels[slot.format])}</p>
                <p>Номер записи: ${booking.id}</p>
                ${booking.status === 'active' ? `
                    <div class="card-actions">
                        <button class="button button-secondary button-small" type="button" data-action="confirm-cancel" data-booking-id="${booking.id}">
                            Отменить запись
                        </button>
                    </div>
                ` : ''}
            </article>
        `;
    }).join('');
}

function renderWaitlist() {
    const entries = waitlistEntries.filter((entry) => entry.student_id === 1);
    document.getElementById('emptyWaitlist').hidden = entries.length > 0;
    document.getElementById('waitlistList').innerHTML = entries.map((entry) => {
        const slot = getSlot(entry.slot_id);
        if (!slot) return '';
        return `
            <article class="list-card">
                <div class="list-card-top">
                    <h3>${escapeHtml(slot.title)}</h3>
                    <span class="status-tag status-${entry.status}">${statusLabels[entry.status]}</span>
                </div>
                <p>${escapeHtml(formatDate(slot.starts_at))}</p>
                <p>Ваша позиция: ${entry.position}</p>
            </article>
        `;
    }).join('');
}

function renderTeacherSlots() {
    const teacherSlots = slots.filter((slot) => slot.teacher_id === 1);
    document.getElementById('teacherSlotList').innerHTML = teacherSlots.map((slot) => `
        <article class="list-card">
            <div class="list-card-top">
                <h3>${escapeHtml(slot.title)}</h3>
                <span class="status-tag status-${slot.status}">${statusLabels[slot.status]}</span>
            </div>
            <p>${escapeHtml(formatDate(slot.starts_at))} · ${escapeHtml(formatLabels[slot.format])}</p>
            <p>Участников: ${slot.occupied} из ${slot.capacity} · Свободно: ${slot.available}</p>
            <div class="card-actions">
                ${slot.status === 'draft' ? `
                    <button class="button button-primary button-small" type="button" data-action="publish" data-slot-id="${slot.id}">
                        Опубликовать
                    </button>
                ` : ''}
                <button class="button button-secondary button-small" type="button" data-action="participants" data-slot-id="${slot.id}">
                    Список участников
                </button>
                <button class="button button-secondary button-small" type="button" data-action="teacher-waitlist" data-slot-id="${slot.id}">
                    Лист ожидания
                </button>
            </div>
        </article>
    `).join('');
}

function renderParticipants() {
    const slot = getSlot(activeSlotId);
    const container = document.getElementById('participantsList');
    if (!slot) return;
    document.getElementById('participantsTitle').textContent = `Участники: ${slot.title}`;
    const participants = participantsBySlot[slot.id] || [];
    if (participants.length === 0) {
        container.innerHTML = '<p class="empty-state">Пока никто не записался.</p>';
        return;
    }
    container.innerHTML = `
        <div class="data-table-wrap">
            <table class="data-table">
                <thead><tr><th scope="col">Студент</th><th scope="col">Статус</th><th scope="col">Действие</th></tr></thead>
                <tbody>
                    ${participants.map((participant) => `
                        <tr>
                            <td>${escapeHtml(participant.student)}</td>
                            <td><span class="status-tag status-${participant.status}">${statusLabels[participant.status]}</span></td>
                            <td>${participant.status === 'active' ? `
                                <button class="button button-secondary button-small" type="button" data-action="attend" data-booking-id="${participant.id}">
                                    Отметить посещение
                                </button>
                            ` : '—'}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}

function renderTeacherWaitlist() {
    const slot = getSlot(activeSlotId);
    const container = document.getElementById('teacherWaitlistList');
    if (!slot) return;
    document.getElementById('teacherWaitlistTitle').textContent = `Очередь: ${slot.title}`;
    const entries = waitlistEntries
        .filter((entry) => entry.slot_id === slot.id)
        .sort((first, second) => first.position - second.position);
    if (entries.length === 0) {
        container.innerHTML = '<p class="empty-state">Лист ожидания пуст.</p>';
        return;
    }
    container.innerHTML = entries.map((entry) => `
        <article class="list-card">
            <div class="list-card-top">
                <h3>Позиция ${entry.position}</h3>
                <span class="status-tag status-${entry.status}">${statusLabels[entry.status]}</span>
            </div>
            <p>Студент №${entry.student_id} · заявка №${entry.id}</p>
            <p>Добавлен: ${escapeHtml(formatDate(entry.created_at))}</p>
        </article>
    `).join('');
}

function setActiveSlot(slotId) {
    activeSlotId = Number(slotId);
}

function addBooking(slotId) {
    const slot = getSlot(slotId);
    if (!slot) return;
    if (slot.available < 1) {
        showToast('Свободных мест нет. Можно встать в лист ожидания.', true);
        return;
    }
    if (bookings.some((booking) =>
        booking.slot_id === slot.id && booking.student_id === 1 && booking.status === 'active')) {
        showToast('Вы уже записаны на это мероприятие.', true);
        return;
    }

    bookings.push({
        id: nextBookingId++,
        slot_id: slot.id,
        student_id: 1,
        status: 'active',
        created_at: new Date().toISOString()
    });
    slot.occupied += 1;
    slot.available -= 1;
    showToast('Вы записаны. Запись появилась в разделе «Мои записи».');
    openView('bookings');
}

function addWaitlistEntry(slotId) {
    const slot = getSlot(slotId);
    if (!slot) return;
    const existing = waitlistEntries.some((entry) =>
        entry.slot_id === slot.id && entry.student_id === 1 &&
        ['waiting', 'notified'].includes(entry.status));
    if (existing) {
        showToast('Вы уже ожидаете место на этом мероприятии.', true);
        return;
    }

    const lastPosition = waitlistEntries
        .filter((entry) => entry.slot_id === slot.id)
        .reduce((maximum, entry) => Math.max(maximum, entry.position), 0);
    waitlistEntries.push({
        id: nextWaitlistId++,
        slot_id: slot.id,
        student_id: 1,
        position: lastPosition + 1,
        status: 'waiting',
        created_at: new Date().toISOString()
    });
    showToast(`Вы добавлены в лист ожидания. Ваша позиция: ${lastPosition + 1}.`);
    openView('waitlist');
}

function openConfirmation(action, message) {
    pendingAction = action;
    document.getElementById('dialogMessage').textContent = message;
    document.getElementById('confirmDialog').showModal();
}

function confirmAction() {
    if (!pendingAction) return;
    if (pendingAction.type === 'cancel-booking') {
        const booking = bookings.find((item) => item.id === pendingAction.bookingId);
        if (booking && booking.status === 'active') {
            booking.status = 'cancelled';
            const slot = getSlot(booking.slot_id);
            if (slot) {
                slot.occupied = Math.max(0, slot.occupied - 1);
                slot.available = Math.min(slot.capacity, slot.available + 1);
            }
            showToast('Запись отменена.');
            renderBookings();
        }
    }
    pendingAction = null;
}

function clearFormErrors() {
    document.querySelectorAll('[data-error-for]').forEach((element) => {
        element.textContent = '';
    });
    document.querySelectorAll('.input-invalid').forEach((input) => {
        input.classList.remove('input-invalid');
        input.removeAttribute('aria-invalid');
    });
    document.getElementById('slotFormError').hidden = true;
}

function setFieldError(fieldName, message) {
    const field = document.querySelector(`[name="${fieldName}"]`);
    const error = document.querySelector(`[data-error-for="${fieldName}"]`);
    if (field) {
        field.classList.add('input-invalid');
        field.setAttribute('aria-invalid', 'true');
    }
    if (error) error.textContent = message;
}

function validateSlotForm(formData) {
    clearFormErrors();
    const errors = [];
    const title = String(formData.get('title') || '').trim();
    const startsAt = String(formData.get('starts_at') || '');
    const endsAt = String(formData.get('ends_at') || '');
    const format = String(formData.get('format') || '');
    const onlineUrl = String(formData.get('online_url') || '').trim();
    const capacity = Number(formData.get('capacity'));
    const recurring = formData.get('is_recurring') === 'on';
    const recurrenceRule = String(formData.get('recurrence_rule') || '').trim();

    if (title.length < 2) {
        setFieldError('title', 'Тема должна содержать не менее 2 символов.');
        errors.push('Проверьте тему мероприятия.');
    }
    if (!startsAt) {
        setFieldError('starts_at', 'Укажите дату и время начала.');
        errors.push('Укажите время начала.');
    }
    if (!endsAt) {
        setFieldError('ends_at', 'Укажите дату и время окончания.');
        errors.push('Укажите время окончания.');
    }
    if (startsAt && endsAt && new Date(endsAt) <= new Date(startsAt)) {
        setFieldError('ends_at', 'Окончание должно быть позже начала.');
        errors.push('Проверьте интервал мероприятия.');
    }
    if (!['offline', 'online', 'hybrid'].includes(format)) {
        setFieldError('format', 'Выберите формат из списка.');
        errors.push('Выберите формат мероприятия.');
    }
    if (!Number.isInteger(capacity) || capacity < 1 || capacity > 10000) {
        setFieldError('capacity', 'Укажите целое число от 1 до 10 000.');
        errors.push('Проверьте количество мест.');
    }
    if (['online', 'hybrid'].includes(format) && !onlineUrl) {
        setFieldError('online_url', 'Для онлайн- и гибридного формата нужна ссылка.');
        errors.push('Добавьте ссылку для онлайн-подключения.');
    }
    if (recurring && !recurrenceRule) {
        setFieldError('recurrence_rule', 'Укажите правило повторения.');
        errors.push('Заполните правило повторения или отключите повторение.');
    }

    if (errors.length > 0) {
        const errorSummary = document.getElementById('slotFormError');
        errorSummary.textContent = errors.join(' ');
        errorSummary.hidden = false;
        errorSummary.focus();
        return null;
    }
    return {
        title,
        description: String(formData.get('description') || '').trim() || null,
        starts_at: new Date(startsAt).toISOString(),
        ends_at: new Date(endsAt).toISOString(),
        location: String(formData.get('location') || '').trim() || null,
        format,
        online_url: onlineUrl || null,
        capacity,
        is_recurring: recurring,
        recurrence_rule: recurrenceRule || null
    };
}

document.addEventListener('click', (event) => {
    const viewButton = event.target.closest('[data-view]');
    if (viewButton) {
        openView(viewButton.dataset.view);
        return;
    }

    const actionButton = event.target.closest('[data-action]');
    if (!actionButton) return;
    const { action, slotId, bookingId } = actionButton.dataset;

    if (action === 'details') {
        setActiveSlot(slotId);
        openView('detail');
    } else if (action === 'book') {
        addBooking(slotId);
    } else if (action === 'join-waitlist') {
        addWaitlistEntry(slotId);
    } else if (action === 'confirm-cancel') {
        openConfirmation(
            { type: 'cancel-booking', bookingId: Number(bookingId) },
            'Отменить запись? Освободившееся место станет доступно другим студентам.'
        );
    } else if (action === 'publish') {
        const slot = getSlot(slotId);
        if (slot && slot.status === 'draft') {
            slot.status = 'published';
            showToast('Мероприятие опубликовано и доступно в расписании.');
            renderTeacherSlots();
        }
    } else if (action === 'participants') {
        setActiveSlot(slotId);
        openView('participants');
    } else if (action === 'teacher-waitlist') {
        setActiveSlot(slotId);
        openView('teacher-waitlist');
    } else if (action === 'attend') {
        const participant = Object.values(participantsBySlot).flat()
            .find((item) => item.id === Number(bookingId));
        if (participant && participant.status === 'active') {
            participant.status = 'attended';
            showToast('Посещение отмечено.');
            renderParticipants();
        }
    }
});

document.getElementById('slotFilters').addEventListener('submit', (event) => {
    event.preventDefault();
    renderSlots();
});

document.getElementById('confirmDialog').addEventListener('close', (event) => {
    if (event.target.returnValue === 'confirm') confirmAction();
    else pendingAction = null;
});

document.getElementById('slotForm').addEventListener('submit', (event) => {
    event.preventDefault();
    const payload = validateSlotForm(new FormData(event.currentTarget));
    if (!payload) return;

    const slot = {
        id: nextSlotId++,
        teacher_id: 1,
        ...payload,
        status: 'draft',
        occupied: 0,
        available: payload.capacity
    };
    slots.unshift(slot);
    event.currentTarget.reset();
    document.getElementById('slotCapacity').value = '10';
    showToast('Черновик сохранён. Опубликуйте мероприятие из списка.');
    openView('teacher-slots');
});

document.getElementById('slotFormat').addEventListener('change', (event) => {
    const onlineUrl = document.getElementById('slotOnlineUrl');
    onlineUrl.required = ['online', 'hybrid'].includes(event.target.value);
    if (!onlineUrl.required && !onlineUrl.value) {
        onlineUrl.removeAttribute('aria-invalid');
        onlineUrl.classList.remove('input-invalid');
        document.querySelector('[data-error-for="online_url"]').textContent = '';
    }
});

renderSlots();

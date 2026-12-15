COMMENT ON TABLE users IS 'Пользователи системы';
COMMENT ON COLUMN users.role IS 'student=студент, teacher=преподаватель, admin=администратор';
COMMENT ON COLUMN users.is_active IS 'FALSE — учётная запись заблокирована';

COMMENT ON TABLE slots IS 'Слоты мероприятий, создаваемые преподавателями';
COMMENT ON COLUMN slots.format IS 'offline=офлайн, online=онлайн, hybrid=гибрид';
COMMENT ON COLUMN slots.status IS 'draft=черновик, published=опубликован, cancelled=отменён, completed=завершён';

COMMENT ON TABLE bookings IS 'Записи студентов на слоты';
COMMENT ON COLUMN bookings.status IS 'active=активна, cancelled=отменена, attended=посещено';

COMMENT ON TABLE waitlist IS 'Лист ожидания, порядок по position';
COMMENT ON COLUMN waitlist.status IS 'waiting=в очереди, notified=уведомлён, converted=переведён в запись, expired=истёк';

COMMENT ON TABLE notifications IS 'История email-уведомлений';
COMMENT ON COLUMN notifications.status IS 'pending=ожидает, sent=отправлено, failed=ошибка';

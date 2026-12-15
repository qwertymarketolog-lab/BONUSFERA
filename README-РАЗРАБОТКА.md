# Запуск каркаса БОНУСФЕРА

Требуется Docker Engine и Docker Compose plugin.

1. Скопировать `backend/.env.example` в `backend/.env`.
2. Заменить JWT_SECRET на случайный локальный секрет длиной не менее 32 символов. Не коммитить .env.
3. Из корня выполнить `docker compose up --build`.
4. API: http://localhost:8000, Swagger: http://localhost:8000/docs.
5. Создать тестовые аккаунты: `docker compose exec api python -m app.seed_demo`.
6. В другом терминале: `cd frontend && npm install && npm run dev`; открыть http://localhost:3000.

Демо-аккаунты:
- buyer@bonusfera.demo / BuyerDemo2026!
- business@bonusfera.demo / BusinessDemo2026!
- partner@bonusfera.demo / PartnerDemo2026!
- admin@bonusfera.demo / AdminDemo2026!

Пароли публичны и только для локального демо. Не использовать в интернете или production. Публичная регистрация отключена: аккаунты создаются только фиксированным seed-скриптом с синтетическими данными.

Миграция пользователей применяется при запуске API. Текущий срез: PostgreSQL, Alembic, пользователи и роли, вход по JWT, профиль текущего пользователя и первый экран покупателя. Каталог, QR, бонусный журнал и кошелёк карт — следующие этапы. Production hardening, ограничение частоты запросов, MFA и ротация refresh-токенов ещё не реализованы.

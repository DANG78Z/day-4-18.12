# ServiceDesk Core

Модульный REST API для обработки заявок ИТ-поддержки на FastAPI, SQLAlchemy 2 Async и Pydantic v2.

## Запуск

Требуется Python 3.11 или новее.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

Для PostgreSQL укажите `DATABASE_URL` в `.env`, например:
`postgresql+asyncpg://user:password@localhost:5432/servicedesk`.

Swagger UI доступен по адресу `/docs`, ReDoc — `/redoc`.

Регистрация создает пользователя с ролью `client`. Для локальной проверки ролей `agent` и `admin` создайте соответствующих пользователей в базе, установив их `role`.

## Тесты

```powershell
python -m pytest
```

## API

- `POST /auth/register`, `POST /auth/login`
- `POST /tickets`, `GET /tickets`, `GET /tickets/{ticket_id}`
- `PATCH /tickets/{ticket_id}/assignee`, `PATCH /tickets/{ticket_id}/status`
- `POST /tickets/{ticket_id}/comments`, `GET /tickets/{ticket_id}/comments`
- `GET /sla/tickets/{ticket_id}`, `POST /sla/check-overdue`
- `GET /notifications`

# Cohabit MVP - Reputación Verificada para Compañeros de Piso

MVP web mobile-first con foco en 5 diferenciales obligatorios:
- Reputación **solo entre personas con convivencia verificada** en un `Household`.
- Reviews **doble ciego**: se publican cuando ambas partes envían o al vencer 14 días tras fin de convivencia.
- Reviews estructuradas por atributos (`payments`, `cleanliness`, `noise`, `rules`, `communication`) + score 0-100.
- Disputas/moderación con estado `in_review` y derecho a réplica.
- Privacidad by design (income en rangos internos, perfil público safe, export y borrado de cuenta).

## Stack
- Backend: FastAPI + PostgreSQL + SQLAlchemy + Alembic + JWT + Pydantic.
- Frontend: Next.js (App Router) + TypeScript + Tailwind + componentes UI estilo shadcn.

## A) Estructura de carpetas
```text
.
├── backend
│   ├── alembic
│   │   ├── env.py
│   │   ├── script.py.mako
│   │   └── versions
│   │       └── 0001_initial_schema.py
│   ├── app
│   │   ├── core
│   │   │   ├── config.py
│   │   │   ├── rate_limit.py
│   │   │   └── security.py
│   │   ├── routers
│   │   │   ├── auth.py
│   │   │   ├── disputes.py
│   │   │   ├── households.py
│   │   │   ├── reviews.py
│   │   │   └── users.py
│   │   ├── services
│   │   │   └── business.py
│   │   ├── db.py
│   │   ├── deps.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── schemas.py
│   ├── tests
│   │   └── test_rules.py
│   ├── alembic.ini
│   ├── pytest.ini
│   └── requirements.txt
├── frontend
│   ├── app
│   │   ├── disputas/page.tsx
│   │   ├── hogar/page.tsx
│   │   ├── perfil/[id]/page.tsx
│   │   ├── reviews/nueva/page.tsx
│   │   ├── globals.css
│   │   ├── layout.tsx
│   │   └── page.tsx
│   ├── components/ui
│   │   ├── badge.tsx
│   │   ├── button.tsx
│   │   ├── card.tsx
│   │   ├── input.tsx
│   │   ├── progress.tsx
│   │   ├── slider.tsx
│   │   └── textarea.tsx
│   ├── lib/utils.ts
│   ├── package.json
│   ├── postcss.config.js
│   ├── tailwind.config.ts
│   └── tsconfig.json
├── docker-compose.yml
└── README.md
```

## B) Esquema DB (mínimo)
Tablas implementadas:
- `users`
- `households`
- `household_members`
- `reviews`
- `review_attributes`
- `disputes`
- `moderation_actions`

Tabla adicional para requisito de auditoría anti-abuso:
- `audit_logs`

Reglas clave materializadas en esquema:
- `unique(household_id, reviewer_id, reviewee_id)` en `reviews` (evita duplicados por convivencia).
- `check score 0-100` en `reviews` y `review_attributes`.
- Estados con enums para doble ciego, membresía, moderación y disputas.

## C) Migraciones Alembic
Migración inicial:
- `backend/alembic/versions/0001_initial_schema.py`

Comandos:
```bash
cd backend
alembic upgrade head
```

## D) Endpoints OpenAPI con ejemplos (request/response)
Base URL: `/api/v1`

### Auth
- `POST /auth/register`
- `POST /auth/login`

Ejemplo request register:
```json
{
  "email": "ana@example.com",
  "password": "S3gura123",
  "full_name": "Ana Torres",
  "display_name": "Ana",
  "income_range": "medium"
}
```

Ejemplo response login/register:
```json
{
  "access_token": "eyJhbGciOiJI...",
  "token_type": "bearer"
}
```

### Households
- `POST /households/create`
- `POST /households/invite`
- `POST /households/accept`
- `POST /households/leave?household_id=...`
- `POST /households/close?household_id=...`

Ejemplo response create:
```json
{
  "household_id": "1ec0a8ce-3b31-4fe0-b4e1-11c5cfc005d6",
  "status": "active",
  "message": "Invite code: A1B2C3D4"
}
```

### Reviews
- `POST /reviews/create`
- `GET /reviews/status`
- `GET /reviews/public-profile/{user_id}`

Ejemplo request create:
```json
{
  "household_id": "1ec0a8ce-3b31-4fe0-b4e1-11c5cfc005d6",
  "reviewee_id": "8fd6b8b8-3d0d-4c11-8541-2c2a3a7f8c3f",
  "score_overall": 83,
  "tags": ["puntual", "respetuoso"],
  "comment_text": "Buena convivencia y comunicación clara.",
  "attributes": [
    {"attribute": "payments", "score": 90},
    {"attribute": "cleanliness", "score": 75},
    {"attribute": "noise", "score": 80},
    {"attribute": "rules", "score": 85},
    {"attribute": "communication", "score": 88}
  ]
}
```

Ejemplo response create:
```json
{
  "review_id": "fa7e0bf6-f870-4f6e-bdaf-e8f7a536af51",
  "blind_status": "pending",
  "embargo_until": "2026-03-01T09:00:00Z"
}
```

### Disputes
- `POST /disputes/create`
- `GET /disputes/list` (admin)
- `POST /disputes/resolve` (admin)

Ejemplo request resolve:
```json
{
  "dispute_id": "7a5ed86f-262f-46db-bf36-2869d0b6d1fd",
  "outcome": "resolved",
  "resolution_note": "Se mantiene review con advertencia."
}
```

### Users
- `GET /users/me`
- `PATCH /users/me` (control de visibilidad)
- `GET /users/profile/{id}` (safe public)
- `GET /users/export`
- `DELETE /users/delete`

Ejemplo request PATCH /users/me:
```json
{
  "visibility": "private"
}
```

Todos los modelos incluyen ejemplos OpenAPI en `backend/app/schemas.py`.

## E) Reglas de negocio estrictas implementadas
1. No review sin convivencia verificada:
- Se exige membresía real en `household_members` para ambos usuarios.
- Se exige periodo de convivencia superpuesto válido y finalizado.

2. Doble ciego:
- Nueva review nace `pending`.
- Publicación inmediata solo si existe la contraparte del mismo hogar y par.
- Publicación automática al vencer `embargo_until = coexistence_end + 14 días`.

3. Anti-abuso:
- Rate-limit básico por IP+path (`60 req/min`, configurable).
- Restricción de review única por convivencia (constraint + validación app).
- Auditoría de acciones críticas en `audit_logs`.

4. Moderación/disputas:
- Al crear disputa la review pasa a `in_review`.
- Resolución admin vuelve a `active` y registra `moderation_actions`.
- Campo de réplica (`reply_statement`) disponible en disputa.

## F) Front UX mobile-first
Pantallas implementadas en `frontend/app`:
- Onboarding: `frontend/app/page.tsx`
- Crear/unirte hogar: `frontend/app/hogar/page.tsx`
- Perfil con score + breakdown: `frontend/app/perfil/[id]/page.tsx`
- Formulario review por sliders + definiciones: `frontend/app/reviews/nueva/page.tsx`
- Disputa/reply: `frontend/app/disputas/page.tsx`

## G) Tests mínimos backend
Archivo: `backend/tests/test_rules.py`

Cobertura mínima crítica:
- Permisos/membresía para crear review.
- Doble ciego (publica cuando ambos envían).
- Publicación por ventana de 14 días.
- Bloqueo de duplicados por convivencia.

## H) Setup y comandos
### 1) Levantar PostgreSQL
```bash
docker compose up -d
```

### 2) Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

OpenAPI: `http://localhost:8000/docs`

### 3) Tests backend
```bash
cd backend
pytest
```

### 4) Frontend
```bash
cd frontend
npm install
npm run dev
```

App web: `http://localhost:3000`


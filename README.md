# TapMenu — Мультитенантное QR-меню для заведений

Сервис QR-меню на **Django + Django REST Framework + django-unfold** и **React + Vite + Tailwind CSS**.

## Быстрый старт

### 1. Переменные окружения
Скопируйте `.env.example` в `.env` в корне проекта (для локальной разработки достаточно значений по умолчанию).

### 2. Бэкенд
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

### 3. Фронтенд
```powershell
cd frontend
npm install
npm run dev
```

## Демо-картинки в Git
Папка `backend/media/` в `.gitignore`, чтобы загрузки с продакшена не конфликтовали с `git pull`.
Когда обновили логотипы или фото блюд через админку и хотите сохранить их для репозитория и VPS:
```powershell
.\backend\.venv\Scripts\python.exe backend\manage.py export_demo_assets
```
Файлы сохранятся в `backend/demo_assets/` и улетят в Git. На чистом сервере `python manage.py seed_demo` сам подхватит и привяжет все логотипы и фото блюд.

## Демо-аккаунты
- Суперпользователь: `admin` / `admin123` (`/admin/`)
- Зерно & Булка (`/zerna`): `owner_zerna` / `demo1234`
- Огонь & Лаваш (`/ogon-lavash`): `owner_ogon` / `demo1234`
- NOIR & AMBER (`/amber-lounge`): `owner_amber` / `demo1234`

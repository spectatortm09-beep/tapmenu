# GEMINI.md — Мультитенантное QR-меню для заведений

## О проекте
Production-ready сервис QR-меню (Django + React) с общим бэкендом для множества кафе, кофеен, шаурмичных, суши и лаундж-баров. Для гостей каждое заведение открывается по своей ссылке (`/<slug>?table=N`) и выглядит как отдельный мобильный сайт со своим логотипом, цветами, темой, меню и уведомлениями в Telegram.

Принцип развития: **один общий движок + настройки и флажки функций в базе данных (`Venue`)**. Не делай отдельные копии кода под разных клиентов.

## Стек и структура
- `backend/`: Python 3, Django, Django REST Framework, `django-unfold`, `django-cors-headers`, `Pillow`, `python-dotenv`. SQLite для разработки, совместимость с PostgreSQL для продакшена.
- `frontend/`: React + Vite + Tailwind CSS, шрифт `Inter`, mobile-first.
- Корень: `.env.example`, `README.md`, `GEMINI.md`.

## Модели данных (`backend`)
- `Venue`: `name`, `slug` (unique), `icon_emoji`, `logo` (optional), `description_short`, `work_hours`, `theme` (`craft` | `street` | `lounge`), `layout` (`grid` | `list`), `accent_color` (optional hex override), `telegram_chat_id`, `wifi_ssid`, `wifi_password`, `yandex_maps_url`, `gis_url`, `is_active`, флажки функций:
  - `enable_takeaway` (default `True`)
  - `enable_waiter_call` (default `True`)
  - `enable_wifi` (default `True`)
  - `enable_reviews` (default `True`)
- `VenueUserProfile`: привязка `User` к конкретному `Venue`.
- `Category`: `venue` (FK), `name`, `sort_order`.
- `MenuItem`: `venue` (FK), `category` (FK), `name`, `description`, `weight`, `price`, `image` (автосжатие в WebP до ~1000px через `Pillow` при сохранении), `emoji_placeholder`, `in_stock` (стоп-лист), `is_hit`, `is_new`, `is_spicy`, `is_veg`, `sort_order`.
- `ItemSize`: `item` (FK), `label`, `price_delta`.
- `ItemAddon`: `item` (FK), `label`, `price`.
- `Order` / `OrderItem`: история заказов (`order_number`, `mode`, `table_number`, `pickup_time`, `customer_name`, `customer_phone`, `total_price`, `created_at`, выбранные модификаторы и комментарий).

## Правила админки (`django-unfold`)
- Суперпользователь видит и управляет всеми заведениями, меню, заказами и пользователями.
- Владелец кафе (staff-пользователь с `VenueUserProfile`) видит и может менять **только своё** заведение. Обязательно изолируй данные через `get_queryset`, `save_model`, `formfield_for_foreignkey`, `has_change_permission` и `has_delete_permission`.
- В списке блюд (`MenuItem`) держи `list_editable` для `price` и `in_stock` (быстрый стоп-лист с телефона).
- `ItemSize` и `ItemAddon` редактируются через `TabularInline` внутри блюда.
- Поддерживай команду `python manage.py seed_demo` с 3 демо-заведениями (`zerna`, `ogon-lavash`, `amber-lounge`) и отдельными тестовыми аккаунтами владельцев.

## REST API
- `GET /api/venues/<slug>/menu/` — конфиг заведения, тема, цвета, флажки функций, категории и блюда (включая `in_stock`, размеры и добавки).
- `POST /api/venues/<slug>/orders/` — валидация позиций, **пересчёт итоговой суммы только на сервере** (ценам с клиента не доверять), сохранение `Order` в БД и отправка уведомления в Telegram на `venue.telegram_chat_id`. Если `TELEGRAM_BOT_TOKEN` не задан локально — логировать текст в консоль и возвращать `201` с `demo_telegram: true`.
- `POST /api/venues/<slug>/waiter/` — `{ "table": "4" }`, уведомление о вызове официанта в Telegram заведения.

## Дизайн и UX (`frontend`)
- Mobile-first, **без искусственных рамок телефона**. На смартфонах — 100% экрана, на десктопе — центрированная колонка (`max-width: 480px`).
- Роутинг: `/<slug>` открывает меню заведения (читает `?table=N`), `/` показывает аккуратный каталог демо-заведений.
- Темы задаются через CSS-переменные (`data-theme`) + переопределение `--accent` из `accent_color` API:
  - `craft`: фон `#FAF7F2`, карточки `#FFFFFF`, текст `#1F1B18`, акцент `#C26D44`, скругления `18px`.
  - `street`: фон `#F4F5F7`, карточки `#FFFFFF`, текст `#141414`, акцент `#E8412C`, скругления `14px`.
  - `lounge`: фон `#121214`, карточки `#1C1C21`, текст `#F3F3F5`, акцент `#E5A93C`, скругления `14px`.
- Компоненты:
  - Компактная шапка (лого/эмодзи, название, часы работы, бейдж столика, переключатель «В зале / Навынос» при `enable_takeaway`).
  - Липкие категории, поиск, чипсы-фильтры (`Хиты`, `Новинки`, `Острое`, `Без мяса`).
  - Раскладка `grid` (2 колонки) или `list` (горизонтальный список). У фото всегда фиксированный `aspect-ratio: 1/1`. Если фото нет — брендированная заглушка с `emoji_placeholder`.
  - `in_stock: false` — карточка приглушена, пометка «Нет в наличии», добавить нельзя.
  - Шторка товара (Bottom Sheet): описание, вес, выбор размера, добавки-чекбоксы, комментарий для кухни.
  - Кнопки `+ / −` минимум `40×40px`, на карточке `+` превращается в `− qty +`.
  - Плавающая нижняя панель корзины + шторка оформления (автоподстановка столика или время самовывоза + имя/телефон). Корзину сохранять в `localStorage` по `slug` заведения в `try/catch`.
  - Нижний блок сервиса строго по флажкам API: вызов официанта, Wi-Fi (модалка + копирование с fallback), ссылки на отзывы (Яндекс Карты / 2ГИС).

## Безопасность и стандарты разработки
- Никаких секретов, токенов Telegram и ключей на фронтенде — только `.env` на бэкенде.
- Никаких `alert()`, `confirm()`, `prompt()` — только встроенные шторки и тосты.
- Все новые фичи, которые нужны не всем кафе, добавляй через булев флажок в модели `Venue` (по умолчанию `False` для существующих).
- Перед завершением задачи проверяй: миграции применяются чисто, `seed_demo` работает, фронтенд собирается без ошибок, API считает суммы на сервере, а изоляция владельцев в админке не нарушена.

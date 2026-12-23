from datetime import time
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.db import models
from django.utils import timezone
from PIL import Image, ImageOps

User = get_user_model()


def compress_image_to_webp(image_field, max_dimension=1000, quality=85):
    """Сжимает загруженное изображение в формат WebP с ограничением по длинной стороне."""
    if not image_field:
        return

    image_field.seek(0)
    with Image.open(image_field) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode not in ('RGB', 'RGBA'):
            img = img.convert('RGBA' if 'A' in img.getbands() else 'RGB')

        if max(img.width, img.height) > max_dimension:
            img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

        buffer = BytesIO()
        img.save(buffer, format='WEBP', quality=quality, method=6)
        buffer.seek(0)

    stem = Path(image_field.name).stem
    new_name = f'{stem}.webp'
    image_field.save(new_name, ContentFile(buffer.read()), save=False)


class Venue(models.Model):
    THEME_CRAFT = 'craft'
    THEME_STREET = 'street'
    THEME_LOUNGE = 'lounge'
    THEME_CHOICES = [
        (THEME_CRAFT, 'Крафт (кофейня / пекарня)'),
        (THEME_STREET, 'Стритфуд (бургеры / шаурма)'),
        (THEME_LOUNGE, 'Лаундж (кальянная / бар)'),
    ]

    LAYOUT_GRID = 'grid'
    LAYOUT_LIST = 'list'
    LAYOUT_CHOICES = [
        (LAYOUT_GRID, 'Сетка (2 колонки)'),
        (LAYOUT_LIST, 'Список'),
    ]

    name = models.CharField('Название', max_length=120)
    slug = models.SlugField('URL-адрес (slug)', max_length=80, unique=True)
    icon_emoji = models.CharField('Эмодзи-иконка', max_length=16, default='🍽️')
    logo = models.ImageField('Логотип', upload_to='venues/logos/', blank=True, null=True)
    description_short = models.CharField('Короткое описание', max_length=200, blank=True)
    work_hours = models.CharField('Часы работы (старое поле)', max_length=80, blank=True, default='с 09:00 по 22:00')
    work_open = models.TimeField('Открывается в', default=time(9, 0), blank=True, null=True)
    work_close = models.TimeField('Закрывается в', default=time(22, 0), blank=True, null=True)
    work_mon = models.BooleanField('Пн', default=True)
    work_tue = models.BooleanField('Вт', default=True)
    work_wed = models.BooleanField('Ср', default=True)
    work_thu = models.BooleanField('Чт', default=True)
    work_fri = models.BooleanField('Пт', default=True)
    work_sat = models.BooleanField('Сб', default=True)
    work_sun = models.BooleanField('Вс', default=True)
    theme = models.CharField('Тема оформления', max_length=20, choices=THEME_CHOICES, default=THEME_CRAFT)
    layout = models.CharField('Раскладка меню', max_length=20, choices=LAYOUT_CHOICES, default=LAYOUT_GRID)
    accent_color = models.CharField(
        'Акцентный цвет (HEX)',
        max_length=7,
        blank=True,
        help_text='Необязательно. Например: #C26D44',
    )
    telegram_chat_id = models.CharField('Telegram Chat ID', max_length=64, blank=True)
    wifi_ssid = models.CharField('Wi-Fi сеть (SSID)', max_length=80, blank=True)
    wifi_password = models.CharField('Пароль от Wi-Fi', max_length=80, blank=True)
    yandex_maps_url = models.URLField('Ссылка на Яндекс Карты', blank=True)
    gis_url = models.URLField('Ссылка на 2ГИС', blank=True)
    is_active = models.BooleanField('Активно', default=True)

    # Флажки функций
    enable_takeaway = models.BooleanField('Заказ навынос', default=True)
    enable_waiter_call = models.BooleanField('Вызов официанта', default=True)
    enable_wifi = models.BooleanField('Блок Wi-Fi', default=True)
    enable_reviews = models.BooleanField('Ссылки на отзывы', default=True)

    class Meta:
        verbose_name = 'Заведение'
        verbose_name_plural = 'Заведения'
        ordering = ['name']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_logo_name = self.logo.name if self.logo else None

    _DAY_SHORT = ('Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс')
    _DAY_SHORT_LOWER = ('пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'вс')

    @property
    def working_weekdays(self):
        flags = (
            self.work_mon,
            self.work_tue,
            self.work_wed,
            self.work_thu,
            self.work_fri,
            self.work_sat,
            self.work_sun,
        )
        return [idx for idx, enabled in enumerate(flags) if enabled]

    @property
    def work_days_display(self) -> str:
        days = self.working_weekdays
        if not days:
            return 'Временно закрыто'
        if len(days) == 7:
            return 'Ежедневно'
        # Группируем подряд идущие дни в диапазоны (например: Пн–Пт)
        ranges = []
        start = prev = days[0]
        for d in days[1:]:
            if d == prev + 1:
                prev = d
            else:
                ranges.append((start, prev))
                start = prev = d
        ranges.append((start, prev))
        parts = []
        for a, b in ranges:
            if a == b:
                parts.append(self._DAY_SHORT[a])
            elif b == a + 1:
                parts.append(f'{self._DAY_SHORT[a]}, {self._DAY_SHORT[b]}')
            else:
                parts.append(f'{self._DAY_SHORT[a]}–{self._DAY_SHORT[b]}')
        return ', '.join(parts)

    @property
    def work_hours_display(self) -> str:
        if self.work_open and self.work_close:
            time_str = f'с {self.work_open:%H:%M} по {self.work_close:%H:%M}'
            days = self.working_weekdays
            if len(days) == 7:
                return time_str
            return f'{self.work_days_display}, {time_str}'
        return self.work_hours or ''

    def get_work_status(self, now_dt=None):
        """Возвращает (is_open_now, status_text) с учётом дней недели и ночного графика."""
        if not self.work_open or not self.work_close:
            return None, self.work_hours or ''
        days = self.working_weekdays
        if not days:
            return False, 'Временно закрыто'

        local_now = now_dt or timezone.localtime()
        now_time = local_now.time()
        wd = local_now.weekday()
        prev_wd = (wd - 1) % 7

        if self.work_open == self.work_close:
            if wd in days:
                return True, 'Открыто круглосуточно'
            is_open = False
        elif self.work_open < self.work_close:
            is_open = (wd in days) and (self.work_open <= now_time < self.work_close)
        else:
            # Ночной режим работы (например, с 17:00 до 03:00)
            is_open = ((wd in days) and (now_time >= self.work_open)) or (
                (prev_wd in days) and (now_time < self.work_close)
            )

        if is_open:
            return True, f'Открыто до {self.work_close:%H:%M}'

        # Закрыто: ищем ближайшее открытие
        if wd in days and now_time < self.work_open:
            return False, f'Закрыто до {self.work_open:%H:%M}'

        for offset in range(1, 8):
            next_wd = (wd + offset) % 7
            if next_wd in days:
                if offset == 1:
                    return False, f'Закрыто до завтра, {self.work_open:%H:%M}'
                return False, f'Закрыто до {self._DAY_SHORT_LOWER[next_wd]} {self.work_open:%H:%M}'

        return False, 'Временно закрыто'

    @property
    def is_open_now(self):
        return self.get_work_status()[0]

    @property
    def work_status_text(self) -> str:
        return self.get_work_status()[1]

    def save(self, *args, **kwargs):
        is_new = self._state.adding
        if self.work_open and self.work_close:
            self.work_hours = f'с {self.work_open:%H:%M} по {self.work_close:%H:%M}'
        if self.logo and (is_new or self.logo.name != self._original_logo_name):
            compress_image_to_webp(self.logo, max_dimension=600)
        super().save(*args, **kwargs)
        self._original_logo_name = self.logo.name if self.logo else None
        if is_new:
            create_default_tags_for_venue(self)

    def __str__(self):
        return f'{self.icon_emoji} {self.name}'


class VenueUserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='venue_profile',
        verbose_name='Пользователь',
    )
    venue = models.ForeignKey(
        Venue,
        on_delete=models.CASCADE,
        related_name='staff_profiles',
        verbose_name='Заведение',
    )

    class Meta:
        verbose_name = 'Привязка владельца к заведению'
        verbose_name_plural = 'Привязки владельцев к заведениям'

    def __str__(self):
        return f'{self.user.username} → {self.venue.name}'


class Category(models.Model):
    venue = models.ForeignKey(
        Venue,
        on_delete=models.CASCADE,
        related_name='categories',
        verbose_name='Заведение',
    )
    name = models.CharField('Название категории', max_length=100)
    sort_order = models.PositiveIntegerField('Порядок сортировки', default=0)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['sort_order', 'id']

    def __str__(self):
        return f'{self.name} ({self.venue.name})'


DEFAULT_VENUE_TAGS = [
    ('Хит', '🔥', '#E8412C', 1),
    ('Новинка', '✨', '#C26D44', 2),
    ('Острое', '🌶️', '#D93025', 3),
    ('Без мяса', '🥬', '#2E7D32', 4),
]


def create_default_tags_for_venue(venue):
    """Создаёт стандартный набор редактируемых меток для нового заведения."""
    for name, emoji, color, sort_order in DEFAULT_VENUE_TAGS:
        Tag.objects.get_or_create(
            venue=venue,
            name=name,
            defaults={'emoji': emoji, 'color': color, 'sort_order': sort_order, 'is_active': True},
        )


class Tag(models.Model):
    venue = models.ForeignKey(
        Venue,
        on_delete=models.CASCADE,
        related_name='tags',
        verbose_name='Заведение',
    )
    name = models.CharField('Название метки', max_length=40)
    emoji = models.CharField('Эмодзи', max_length=16, blank=True, default='🏷️')
    color = models.CharField(
        'Цвет текста/акцента (HEX)',
        max_length=7,
        blank=True,
        help_text='Необязательно. Например: #E8412C',
    )
    is_active = models.BooleanField('Показывать в меню', default=True)
    sort_order = models.PositiveIntegerField('Порядок сортировки', default=0)

    class Meta:
        verbose_name = 'Метка (бейдж)'
        verbose_name_plural = 'Метки (бейджи)'
        ordering = ['sort_order', 'id']
        unique_together = ('venue', 'name')

    def __str__(self):
        prefix = f'{self.emoji} ' if self.emoji else ''
        return f'{prefix}{self.name} ({self.venue.name})'


class MenuItem(models.Model):
    venue = models.ForeignKey(
        Venue,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Заведение',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Категория',
    )
    name = models.CharField('Название блюда', max_length=140)
    description = models.TextField('Описание', blank=True)
    weight = models.CharField('Вес / объём', max_length=40, blank=True)
    price = models.DecimalField('Цена (₽)', max_digits=10, decimal_places=2)
    image = models.ImageField('Фото', upload_to='menu_items/', blank=True, null=True)
    emoji_placeholder = models.CharField('Эмодзи-заглушка', max_length=16, default='🍽️', blank=True)
    in_stock = models.BooleanField('В наличии', default=True)
    is_hit = models.BooleanField('Хит', default=False)
    is_new = models.BooleanField('Новинка', default=False)
    is_spicy = models.BooleanField('Острое', default=False)
    is_veg = models.BooleanField('Без мяса', default=False)
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='items',
        verbose_name='Свои метки',
    )
    sort_order = models.PositiveIntegerField('Порядок сортировки', default=0)

    class Meta:
        verbose_name = 'Позиция меню'
        verbose_name_plural = 'Позиции меню'
        ordering = ['sort_order', 'id']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._original_image_name = self.image.name if self.image else None

    def save(self, *args, **kwargs):
        if self.image and (self._state.adding or self.image.name != self._original_image_name):
            compress_image_to_webp(self.image, max_dimension=1000)
        super().save(*args, **kwargs)
        self._original_image_name = self.image.name if self.image else None

    def __str__(self):
        return f'{self.name} — {int(self.price) if self.price == int(self.price) else self.price} ₽'


class ItemSize(models.Model):
    item = models.ForeignKey(
        MenuItem,
        on_delete=models.CASCADE,
        related_name='sizes',
        verbose_name='Блюдо',
    )
    label = models.CharField('Размер / объём', max_length=60)
    price_delta = models.DecimalField('Доплата к цене (₽)', max_digits=10, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Размер / вариант'
        verbose_name_plural = 'Размеры / варианты'
        ordering = ['price_delta', 'id']

    def __str__(self):
        return f'{self.label} (+{self.price_delta} ₽)'


class ItemAddon(models.Model):
    item = models.ForeignKey(
        MenuItem,
        on_delete=models.CASCADE,
        related_name='addons',
        verbose_name='Блюдо',
    )
    label = models.CharField('Добавка', max_length=80)
    price = models.DecimalField('Цена (₽)', max_digits=10, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Добавка'
        verbose_name_plural = 'Добавки'
        ordering = ['price', 'id']

    def __str__(self):
        return f'{self.label} (+{self.price} ₽)'


class Order(models.Model):
    MODE_DINE_IN = 'dine_in'
    MODE_TAKEAWAY = 'takeaway'
    MODE_CHOICES = [
        (MODE_DINE_IN, 'В зале'),
        (MODE_TAKEAWAY, 'Навынос'),
    ]

    venue = models.ForeignKey(
        Venue,
        on_delete=models.CASCADE,
        related_name='orders',
        verbose_name='Заведение',
    )
    order_number = models.CharField('Номер заказа', max_length=32)
    mode = models.CharField('Формат', max_length=20, choices=MODE_CHOICES, default=MODE_DINE_IN)
    table_number = models.CharField('Номер стола', max_length=20, blank=True)
    pickup_time = models.CharField('Время самовывоза', max_length=40, blank=True)
    customer_name = models.CharField('Имя гостя', max_length=100, blank=True)
    customer_phone = models.CharField('Телефон', max_length=30, blank=True)
    total_price = models.DecimalField('Итого (₽)', max_digits=10, decimal_places=2)
    created_at = models.DateTimeField('Создан', auto_now_add=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ #{self.order_number} ({self.venue.name}) — {self.total_price} ₽'


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Заказ',
    )
    menu_item = models.ForeignKey(
        MenuItem,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Позиция меню',
    )
    item_name = models.CharField('Название позиции', max_length=140)
    size_label = models.CharField('Размер', max_length=60, blank=True)
    addons_summary = models.TextField('Добавки', blank=True)
    quantity = models.PositiveIntegerField('Количество', default=1)
    unit_price = models.DecimalField('Цена за единицу (₽)', max_digits=10, decimal_places=2)
    line_total = models.DecimalField('Сумма (₽)', max_digits=10, decimal_places=2)
    comment = models.TextField('Комментарий для кухни', blank=True)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.item_name} × {self.quantity}'

import json
from datetime import time
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.core.files import File
from django.core.management.base import BaseCommand
from django.db import transaction

from menu.models import (
    Category,
    ItemAddon,
    ItemSize,
    MenuItem,
    Order,
    OrderItem,
    Tag,
    Venue,
    VenueUserProfile,
    create_default_tags_for_venue,
)

User = get_user_model()


DEMO_DATA = [
    {
        'venue': {
            'name': 'Зерно & Булка',
            'slug': 'zerna',
            'icon_emoji': '☕',
            'description_short': 'Артизанская пекарня & спешелти кофе',
            'work_open': time(8, 0),
            'work_close': time(22, 0),
            'theme': Venue.THEME_CRAFT,
            'layout': Venue.LAYOUT_GRID,
            'accent_color': '#C26D44',
            'telegram_chat_id': '',
            'wifi_ssid': 'Zerna_Guest',
            'wifi_password': 'coffee2026',
            'yandex_maps_url': 'https://yandex.ru/maps/',
            'gis_url': 'https://2gis.ru/',
            'enable_takeaway': True,
            'enable_waiter_call': True,
            'enable_wifi': True,
            'enable_reviews': True,
        },
        'owner': ('owner_zerna', 'demo1234'),
        'categories': [
            {
                'name': 'Кофе & Напитки',
                'items': [
                    {
                        'name': 'Капучино',
                        'description': 'Классический эспрессо на зерне из Эфиопии с шелковистой молочной пенкой.',
                        'weight': '250 мл',
                        'price': Decimal('240'),
                        'emoji_placeholder': '☕',
                        'is_hit': True,
                        'sizes': [('250 мл', Decimal('0')), ('350 мл', Decimal('60')), ('450 мл', Decimal('110'))],
                        'addons': [('Овсяное молоко', Decimal('70')), ('Сироп солёная карамель', Decimal('50')), ('Двойной эспрессо', Decimal('80'))],
                    },
                    {
                        'name': 'Айс цитрус-кофе',
                        'description': 'Двойной эспрессо, свежевыжатый апельсиновый сок и тростниковый сироп со льдом.',
                        'weight': '350 мл',
                        'price': Decimal('320'),
                        'emoji_placeholder': '🍊',
                        'is_new': True,
                        'is_veg': True,
                        'sizes': [('350 мл', Decimal('0')), ('450 мл', Decimal('70'))],
                        'addons': [('Долька грейпфрута', Decimal('40'))],
                    },
                    {
                        'name': 'Раф лавандовый',
                        'description': 'Сливочный кофе с натуральным экстрактом горной лаванды и ванилью.',
                        'weight': '300 мл',
                        'price': Decimal('310'),
                        'emoji_placeholder': '🪻',
                        'is_hit': True,
                        'sizes': [('300 мл', Decimal('0')), ('400 мл', Decimal('70'))],
                        'addons': [('Кокосовые сливки', Decimal('80'))],
                    },
                    {
                        'name': 'Матча-латте',
                        'description': 'Церемониальный японский зелёный чай Удзи с тёплым молоком.',
                        'weight': '300 мл',
                        'price': Decimal('340'),
                        'emoji_placeholder': '🍵',
                        'is_veg': True,
                        'in_stock': False,
                        'sizes': [('300 мл', Decimal('0'))],
                        'addons': [('Миндальное молоко', Decimal('70'))],
                    },
                ],
            },
            {
                'name': 'Выпечка',
                'items': [
                    {
                        'name': 'Миндальный круассан',
                        'description': 'Хрустящее слоёное тесто на сливочном масле с миндальным франжипаном и лепестками.',
                        'weight': '140 г',
                        'price': Decimal('290'),
                        'emoji_placeholder': '🥐',
                        'is_hit': True,
                        'is_veg': True,
                    },
                    {
                        'name': 'Булочка с кардамоном',
                        'description': 'Скандинавская сдоба с молотым зелёным кардамоном и жемчужным сахаром.',
                        'weight': '120 г',
                        'price': Decimal('210'),
                        'emoji_placeholder': '🥨',
                        'is_new': True,
                        'is_veg': True,
                    },
                ],
            },
            {
                'name': 'Завтраки',
                'items': [
                    {
                        'name': 'Панкейки с ягодами',
                        'description': 'Пышная стопка домашних панкейков со свежей голубикой, малиной и кленовым сиропом.',
                        'weight': '260 г',
                        'price': Decimal('360'),
                        'emoji_placeholder': '🥞',
                        'is_hit': True,
                        'is_veg': True,
                        'addons': [('Крем-чиз мусс', Decimal('70')), ('Доп. кленовый сироп', Decimal('60'))],
                    },
                    {
                        'name': 'Скрэмбл с авокадо',
                        'description': 'Нежные фермерские яйца, спелый авокадо и тост на закваске.',
                        'weight': '240 г',
                        'price': Decimal('420'),
                        'emoji_placeholder': '🥑',
                        'is_veg': True,
                        'addons': [('Слабосолёный лосось', Decimal('190'))],
                    },
                ],
            },
        ],
    },
    {
        'venue': {
            'name': 'Огонь & Лаваш',
            'slug': 'ogon-lavash',
            'icon_emoji': '🔥',
            'description_short': 'Стритфуд • Бургеры • Суши • Шаурма',
            'work_open': time(10, 0),
            'work_close': time(23, 30),
            'theme': Venue.THEME_STREET,
            'layout': Venue.LAYOUT_LIST,
            'accent_color': '#E8412C',
            'telegram_chat_id': '',
            'wifi_ssid': 'Ogon_Free',
            'wifi_password': 'lavash777',
            'yandex_maps_url': 'https://yandex.ru/maps/',
            'gis_url': 'https://2gis.ru/',
            'enable_takeaway': True,
            'enable_waiter_call': True,
            'enable_wifi': True,
            'enable_reviews': True,
        },
        'owner': ('owner_ogon', 'demo1234'),
        'categories': [
            {
                'name': 'Шаурма',
                'items': [
                    {
                        'name': 'Шаурма на углях с курицей',
                        'description': 'Сочное куриное бедро с гриля, чесночный соус тум, маринованные огурчики, фри, хрустящий лаваш.',
                        'weight': '320 г',
                        'price': Decimal('340'),
                        'emoji_placeholder': '🌯',
                        'is_hit': True,
                        'sizes': [('Стандарт 320 г', Decimal('0')), ('XL 450 г', Decimal('110'))],
                        'addons': [('Халапеньо', Decimal('40')), ('Сыр чеддер', Decimal('60')), ('Двойное мясо', Decimal('120'))],
                    },
                    {
                        'name': 'Острая шаурма с говядиной',
                        'description': 'Пряная рубленая говядина, чеддер, халапеньо, кукурузная сальса в обжаренной тортилье.',
                        'weight': '290 г',
                        'price': Decimal('390'),
                        'emoji_placeholder': '🌮',
                        'is_spicy': True,
                        'is_new': True,
                        'addons': [('Соус шрирача', Decimal('40')), ('Сыр моцарелла', Decimal('60'))],
                    },
                    {
                        'name': 'Фалафель-ролл',
                        'description': 'Хрустящие нутовые шарики, хумус, свежие томаты, салат айсберг и соус тахини.',
                        'weight': '300 г',
                        'price': Decimal('310'),
                        'emoji_placeholder': '🥗',
                        'is_veg': True,
                    },
                ],
            },
            {
                'name': 'Бургеры',
                'items': [
                    {
                        'name': 'Двойной смэш-чизбургер',
                        'description': 'Две котлеты из мраморной говядины, двойной чеддер, фирменный соус, пикули и булочка бриошь.',
                        'weight': '350 г',
                        'price': Decimal('520'),
                        'emoji_placeholder': '🍔',
                        'is_hit': True,
                        'addons': [('Хрустящий бекон', Decimal('90')), ('Картофель фри', Decimal('140'))],
                    },
                    {
                        'name': 'Бургер Чипотле',
                        'description': 'Говяжья котлета, дымный острый соус чипотле, кольца красного лука и плавленый сыр.',
                        'weight': '310 г',
                        'price': Decimal('460'),
                        'emoji_placeholder': '🌶️',
                        'is_spicy': True,
                        'in_stock': False,
                    },
                ],
            },
            {
                'name': 'Суши и роллы',
                'items': [
                    {
                        'name': 'Ролл Филадельфия с лососем',
                        'description': 'Свежий атлантический лосось, сливочный сыр, авокадо, огурец, 8 шт.',
                        'weight': '240 г',
                        'price': Decimal('590'),
                        'emoji_placeholder': '🍣',
                        'is_hit': True,
                        'addons': [('Имбирь и васаби доп.', Decimal('50')), ('Соус унаги', Decimal('50'))],
                    },
                ],
            },
            {
                'name': 'Напитки',
                'items': [
                    {
                        'name': 'Домашний лимонад манго-маракуйя',
                        'description': 'Освежающий авторский лимонад с пюре спелого манго и маракуйи.',
                        'weight': '400 мл',
                        'price': Decimal('220'),
                        'emoji_placeholder': '🥤',
                        'is_veg': True,
                    },
                ],
            },
        ],
    },
    {
        'venue': {
            'name': 'NOIR & AMBER',
            'slug': 'amber-lounge',
            'icon_emoji': '🌙',
            'description_short': 'ЛАУНДЖ • КАЛЬЯННАЯ • КОКТЕЙЛИ',
            'work_open': time(17, 0),
            'work_close': time(3, 0),
            'theme': Venue.THEME_LOUNGE,
            'layout': Venue.LAYOUT_LIST,
            'accent_color': '#E5A93C',
            'telegram_chat_id': '',
            'wifi_ssid': 'Amber_VIP',
            'wifi_password': 'noir_amber_24',
            'yandex_maps_url': 'https://yandex.ru/maps/',
            'gis_url': 'https://2gis.ru/',
            'enable_takeaway': False,
            'enable_waiter_call': True,
            'enable_wifi': True,
            'enable_reviews': True,
        },
        'owner': ('owner_amber', 'demo1234'),
        'categories': [
            {
                'name': 'Авторские коктейли',
                'items': [
                    {
                        'name': 'Дымный Олд Фэшн',
                        'description': 'Бурбон, янтарный биттер, обожжённая цедра апельсина и подача с ароматом гикори.',
                        'weight': '120 мл',
                        'price': Decimal('790'),
                        'emoji_placeholder': '🥃',
                        'is_hit': True,
                    },
                    {
                        'name': 'Шафран & Цитрус (б/а)',
                        'description': 'Авторские безалкогольные ботаникалы, свежий цитрус, колотый лёд, нити шафрана и сушёный апельсин.',
                        'weight': '280 мл',
                        'price': Decimal('540'),
                        'emoji_placeholder': '🍹',
                        'is_new': True,
                        'is_veg': True,
                    },
                ],
            },
            {
                'name': 'Премиум кальяны',
                'items': [
                    {
                        'name': 'Золотой час',
                        'description': 'Премиальный купаж тёмного листа, пряный цитрус, мята и флёрдоранж.',
                        'weight': 'Чаша',
                        'price': Decimal('1900'),
                        'emoji_placeholder': '💨',
                        'is_hit': True,
                        'sizes': [('Классическая чаша', Decimal('0')), ('На грейпфруте', Decimal('450'))],
                        'addons': [('Замена чаши', Decimal('900'))],
                    },
                    {
                        'name': 'Ночной янтарь',
                        'description': 'Глубокий хвойно-ягодный микс с лёгкой прохладой и нотами бергамота.',
                        'weight': 'Чаша',
                        'price': Decimal('1800'),
                        'emoji_placeholder': '✨',
                        'is_new': True,
                    },
                ],
            },
            {
                'name': 'Закуски',
                'items': [
                    {
                        'name': 'Брускетта с лососем и каперсами',
                        'description': 'Лосось домашнего копчения, сливочный сыр с травами, каперсы и микрозелень.',
                        'weight': '180 г',
                        'price': Decimal('690'),
                        'emoji_placeholder': '🥖',
                        'is_hit': True,
                    },
                    {
                        'name': 'Трюфельный картофель с пармезаном',
                        'description': 'Хрустящие дольки с трюфельным маслом и выдержанным пармезаном.',
                        'weight': '200 г',
                        'price': Decimal('490'),
                        'emoji_placeholder': '🍟',
                        'is_veg': True,
                    },
                ],
            },
        ],
    },
]


def grant_owner_permissions(user: User):
    models_to_grant = [
        (Venue, ('view', 'change')),
        (Category, ('view', 'add', 'change', 'delete')),
        (Tag, ('view', 'add', 'change', 'delete')),
        (MenuItem, ('view', 'add', 'change', 'delete')),
        (ItemSize, ('view', 'add', 'change', 'delete')),
        (ItemAddon, ('view', 'add', 'change', 'delete')),
        (Order, ('view',)),
        (OrderItem, ('view',)),
    ]
    perms = []
    for model, actions in models_to_grant:
        ct = ContentType.objects.get_for_model(model)
        for action in actions:
            codename = f'{action}_{model._meta.model_name}'
            perm = Permission.objects.filter(content_type=ct, codename=codename).first()
            if perm:
                perms.append(perm)
    user.user_permissions.set(perms)


class Command(BaseCommand):
    help = 'Заполняет БД демо-заведениями (zerna, ogon-lavash, amber-lounge) и аккаунтами владельцев.'

    @transaction.atomic
    def handle(self, *args, **options):
        assets_dir = Path(settings.BASE_DIR) / 'demo_assets'
        manifest_path = assets_dir / 'manifest.json'
        manifest = {'logos': {}, 'items': {}}
        if manifest_path.exists():
            try:
                manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            except Exception:
                pass

        superuser, created = User.objects.get_or_create(
            username='admin',
            defaults={'is_staff': True, 'is_superuser': True, 'email': 'admin@tapmenu.local'},
        )
        if created:
            superuser.set_password('admin123')
            superuser.save()
            self.stdout.write(self.style.SUCCESS('Создан суперпользователь: admin / admin123'))

        for entry in DEMO_DATA:
            v_data = entry['venue']
            venue, _ = Venue.objects.update_or_create(
                slug=v_data['slug'],
                defaults=v_data,
            )

            logo_rel = manifest.get('logos', {}).get(venue.slug)
            if logo_rel and not venue.logo:
                logo_path = assets_dir / logo_rel
                if logo_path.exists():
                    with open(logo_path, 'rb') as f:
                        venue.logo.save(logo_path.name, File(f), save=True)

            username, password = entry['owner']
            owner_user, owner_created = User.objects.get_or_create(
                username=username,
                defaults={'is_staff': True, 'is_superuser': False},
            )
            if owner_created:
                owner_user.set_password(password)
            owner_user.is_staff = True
            owner_user.save()
            grant_owner_permissions(owner_user)

            VenueUserProfile.objects.update_or_create(
                user=owner_user,
                defaults={'venue': venue},
            )

            create_default_tags_for_venue(venue)
            default_tag_map = {
                'is_hit': Tag.objects.filter(venue=venue, name='Хит').first(),
                'is_new': Tag.objects.filter(venue=venue, name='Новинка').first(),
                'is_spicy': Tag.objects.filter(venue=venue, name='Острое').first(),
                'is_veg': Tag.objects.filter(venue=venue, name='Без мяса').first(),
            }

            for c_idx, cat_data in enumerate(entry['categories'], start=1):
                category, _ = Category.objects.update_or_create(
                    venue=venue,
                    name=cat_data['name'],
                    defaults={'sort_order': c_idx},
                )
                for i_idx, item_data in enumerate(cat_data['items'], start=1):
                    item_defaults = {
                        'category': category,
                        'description': item_data.get('description', ''),
                        'weight': item_data.get('weight', ''),
                        'price': item_data['price'],
                        'emoji_placeholder': item_data.get('emoji_placeholder', '🍽️'),
                        'in_stock': item_data.get('in_stock', True),
                        'is_hit': item_data.get('is_hit', False),
                        'is_new': item_data.get('is_new', False),
                        'is_spicy': item_data.get('is_spicy', False),
                        'is_veg': item_data.get('is_veg', False),
                        'sort_order': i_idx,
                    }
                    item, _ = MenuItem.objects.update_or_create(
                        venue=venue,
                        name=item_data['name'],
                        defaults=item_defaults,
                    )
                    item_rel = manifest.get('items', {}).get(venue.slug, {}).get(item.name)
                    if item_rel and not item.image:
                        img_path = assets_dir / item_rel
                        if img_path.exists():
                            with open(img_path, 'rb') as f:
                                item.image.save(img_path.name, File(f), save=True)
                    for flag_name, tag_obj in default_tag_map.items():
                        if tag_obj and item_data.get(flag_name, False):
                            item.tags.add(tag_obj)

                    for s_label, s_delta in item_data.get('sizes', []):
                        ItemSize.objects.update_or_create(
                            item=item,
                            label=s_label,
                            defaults={'price_delta': s_delta},
                        )
                    for a_label, a_price in item_data.get('addons', []):
                        ItemAddon.objects.update_or_create(
                            item=item,
                            label=a_label,
                            defaults={'price': a_price},
                        )

            demo_tags = {
                'zerna': [
                    ('Спешелти', '🫘', '#7B4B2A', ['Капучино', 'Раф лавандовый']),
                    ('Без сахара', '🌿', '#2E7D32', ['Айс цитрус-кофе']),
                ],
                'ogon-lavash': [
                    ('Сытное', '💪', '#C0392B', ['Шаурма на углях с курицей', 'Двойной смэш-чизбургер']),
                ],
                'amber-lounge': [
                    ('Авторское', '⭐', '#E5A93C', ['Дымный Олд Фэшн', 'Золотой час']),
                ],
            }
            for t_idx, (t_name, t_emoji, t_color, item_names) in enumerate(demo_tags.get(venue.slug, []), start=1):
                tag, _ = Tag.objects.update_or_create(
                    venue=venue,
                    name=t_name,
                    defaults={'emoji': t_emoji, 'color': t_color, 'sort_order': t_idx},
                )
                for target_item in MenuItem.objects.filter(venue=venue, name__in=item_names):
                    target_item.tags.add(tag)

            self.stdout.write(
                self.style.SUCCESS(
                    f'Готово: {venue.name} (/{venue.slug}) | владелец: {username} / {password}'
                )
            )

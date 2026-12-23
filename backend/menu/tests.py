from decimal import Decimal
from io import BytesIO

from django.contrib.admin.sites import AdminSite
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import RequestFactory, TestCase
from PIL import Image
from rest_framework.test import APIClient

from .admin import CategoryAdmin, MenuItemAdmin, OrderAdmin, TagAdmin, VenueAdmin
from .models import Category, ItemAddon, ItemSize, MenuItem, Order, Tag, Venue, VenueUserProfile

User = get_user_model()


class TapMenuBackendTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.factory = RequestFactory()
        self.site = AdminSite()

        self.venue_a = Venue.objects.create(
            name='Кафе А',
            slug='cafe-a',
            theme=Venue.THEME_CRAFT,
            layout=Venue.LAYOUT_GRID,
        )
        self.venue_b = Venue.objects.create(
            name='Кафе Б',
            slug='cafe-b',
            theme=Venue.THEME_STREET,
            layout=Venue.LAYOUT_LIST,
        )

        self.cat_a = Category.objects.create(venue=self.venue_a, name='Кофе', sort_order=1)
        self.cat_b = Category.objects.create(venue=self.venue_b, name='Бургеры', sort_order=1)

        self.item_a = MenuItem.objects.create(
            venue=self.venue_a,
            category=self.cat_a,
            name='Латте',
            price=Decimal('250.00'),
            in_stock=True,
        )
        self.size_a = ItemSize.objects.create(item=self.item_a, label='Большой', price_delta=Decimal('70.00'))
        self.addon_a = ItemAddon.objects.create(item=self.item_a, label='Сироп', price=Decimal('50.00'))

        self.item_a_out = MenuItem.objects.create(
            venue=self.venue_a,
            category=self.cat_a,
            name='Раф',
            price=Decimal('300.00'),
            in_stock=False,
        )
        self.item_b = MenuItem.objects.create(
            venue=self.venue_b,
            category=self.cat_b,
            name='Чизбургер',
            price=Decimal('450.00'),
            in_stock=True,
        )

        self.tag_a = Tag.objects.create(venue=self.venue_a, name='Без сахара', emoji='🌿', color='#2E7D32')
        self.tag_b = Tag.objects.create(venue=self.venue_b, name='Сытное', emoji='💪', color='#C0392B')
        self.item_a.tags.add(self.tag_a)

        self.superuser = User.objects.create_superuser('super', 'super@test.local', 'pass1234')
        self.owner_a = User.objects.create_user('owner_a', 'a@test.local', 'pass1234', is_staff=True)
        VenueUserProfile.objects.create(user=self.owner_a, venue=self.venue_a)

    def test_menu_endpoint(self):
        resp = self.client.get('/api/venues/cafe-a/menu/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['venue']['slug'], 'cafe-a')
        self.assertEqual(len(resp.data['categories']), 1)
        self.assertEqual(len(resp.data['items']), 2)
        # 4 дефолтные метки + 1 кастомная ('Без сахара')
        tag_names = [t['name'] for t in resp.data['tags']]
        self.assertIn('Хит', tag_names)
        self.assertIn('Новинка', tag_names)
        self.assertIn('Острое', tag_names)
        self.assertIn('Без мяса', tag_names)
        self.assertIn('Без сахара', tag_names)
        latte_data = next(i for i in resp.data['items'] if i['id'] == self.item_a.id)
        self.assertEqual([t['name'] for t in latte_data['tags']], ['Без сахара'])

        # Отключение метки сразу скрывает её из фильтров и карточек блюд
        self.tag_a.is_active = False
        self.tag_a.save()
        resp_after = self.client.get('/api/venues/cafe-a/menu/')
        self.assertNotIn('Без сахара', [t['name'] for t in resp_after.data['tags']])
        latte_after = next(i for i in resp_after.data['items'] if i['id'] == self.item_a.id)
        self.assertEqual(latte_after['tags'], [])

    def test_order_server_price_calculation(self):
        payload = {
            'mode': 'dine_in',
            'table_number': '4',
            'customer_name': 'Анна',
            'total_price': 1,  # попытка подмены с клиента игнорируется
            'items': [
                {
                    'item_id': self.item_a.id,
                    'size_id': self.size_a.id,
                    'addon_ids': [self.addon_a.id],
                    'quantity': 2,
                    'comment': 'Без сахара',
                }
            ],
        }
        resp = self.client.post('/api/venues/cafe-a/orders/', payload, format='json')
        self.assertEqual(resp.status_code, 201)
        # (250 + 70 + 50) * 2 = 740
        self.assertEqual(resp.data['total_price'], 740.0)
        self.assertTrue(resp.data['demo_telegram'])

        order = Order.objects.get(venue=self.venue_a)
        self.assertEqual(order.total_price, Decimal('740.00'))
        self.assertEqual(order.items.count(), 1)

    def test_order_rejects_out_of_stock_item(self):
        payload = {
            'mode': 'dine_in',
            'table_number': '2',
            'items': [{'item_id': self.item_a_out.id, 'quantity': 1}],
        }
        resp = self.client.post('/api/venues/cafe-a/orders/', payload, format='json')
        self.assertEqual(resp.status_code, 400)

    def test_waiter_call_endpoint(self):
        resp = self.client.post('/api/venues/cafe-a/waiter/', {'table': '7'}, format='json')
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data['ok'])
        self.assertTrue(resp.data['demo_telegram'])

    def test_public_post_works_while_logged_in_admin_with_csrf(self):
        csrf_client = APIClient(enforce_csrf_checks=True)
        csrf_client.force_login(self.owner_a)
        waiter_resp = csrf_client.post('/api/venues/cafe-a/waiter/', {'table': '3'}, format='json')
        self.assertEqual(waiter_resp.status_code, 200)
        order_resp = csrf_client.post(
            '/api/venues/cafe-a/orders/',
            {'mode': 'dine_in', 'table_number': '3', 'items': [{'item_id': self.item_a.id, 'quantity': 1}]},
            format='json',
        )
        self.assertEqual(order_resp.status_code, 201)

    def test_invalid_table_number_rejected(self):
        waiter_resp = self.client.post('/api/venues/cafe-a/waiter/', {'table': '2/admin'}, format='json')
        self.assertEqual(waiter_resp.status_code, 400)
        order_resp = self.client.post(
            '/api/venues/cafe-a/orders/',
            {'mode': 'dine_in', 'table_number': '2/admin', 'items': [{'item_id': self.item_a.id, 'quantity': 1}]},
            format='json',
        )
        self.assertEqual(order_resp.status_code, 400)

    def test_work_hours_display_and_api(self):
        from datetime import datetime, time
        from django.utils import timezone

        self.venue_a.work_open = time(8, 30)
        self.venue_a.work_close = time(23, 0)
        self.venue_a.work_sat = False
        self.venue_a.work_sun = False
        self.venue_a.save()

        self.assertEqual(self.venue_a.work_days_display, 'Пн–Пт')
        tz = timezone.get_current_timezone()

        # Понедельник 10:00 -> открыто до 23:00
        mon_open = timezone.make_aware(datetime(2026, 12, 21, 10, 0), tz)
        self.assertEqual(self.venue_a.get_work_status(mon_open), (True, 'Открыто до 23:00'))

        # Понедельник 07:00 -> закрыто до 08:30
        mon_early = timezone.make_aware(datetime(2026, 12, 21, 7, 0), tz)
        self.assertEqual(self.venue_a.get_work_status(mon_early), (False, 'Закрыто до 08:30'))

        # Пятница 23:30 -> закрыто до пн 08:30
        fri_late = timezone.make_aware(datetime(2026, 12, 25, 23, 30), tz)
        self.assertEqual(self.venue_a.get_work_status(fri_late), (False, 'Закрыто до пн 08:30'))

        # Воскресенье 12:00 -> закрыто до завтра, 08:30
        sun_day = timezone.make_aware(datetime(2026, 12, 27, 12, 0), tz)
        self.assertEqual(self.venue_a.get_work_status(sun_day), (False, 'Закрыто до завтра, 08:30'))

        # Ночная смена 17:00–03:00 (Пн..Вс): во вторник 01:00 открыто до 03:00
        self.venue_b.work_open = time(17, 0)
        self.venue_b.work_close = time(3, 0)
        self.venue_b.save()
        tue_night = timezone.make_aware(datetime(2026, 12, 22, 1, 0), tz)
        self.assertEqual(self.venue_b.get_work_status(tue_night), (True, 'Открыто до 03:00'))

        resp = self.client.get('/api/venues/cafe-a/menu/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['venue']['work_days'], 'Пн–Пт')
        self.assertIn('work_status_text', resp.data['venue'])
        self.assertEqual(resp.data['venue']['work_open'], '08:30')
        self.assertEqual(resp.data['venue']['work_close'], '23:00')
        self.assertIn('is_open_now', resp.data['venue'])

    def test_admin_owner_isolation(self):
        req = self.factory.get('/admin/')
        req.user = self.owner_a

        venue_admin = VenueAdmin(Venue, self.site)
        cat_admin = CategoryAdmin(Category, self.site)
        item_admin = MenuItemAdmin(MenuItem, self.site)
        order_admin = OrderAdmin(Order, self.site)

        self.assertEqual(list(venue_admin.get_queryset(req)), [self.venue_a])
        self.assertEqual(list(cat_admin.get_queryset(req)), [self.cat_a])
        self.assertEqual(set(item_admin.get_queryset(req)), {self.item_a, self.item_a_out})
        self.assertEqual(list(order_admin.get_queryset(req)), [])

        self.assertFalse(venue_admin.has_change_permission(req, self.venue_b))
        self.assertFalse(item_admin.has_change_permission(req, self.item_b))
        self.assertFalse(item_admin.has_delete_permission(req, self.item_b))

        req_super = self.factory.get('/admin/')
        req_super.user = self.superuser
        self.assertEqual(venue_admin.get_queryset(req_super).count(), 2)
        self.assertEqual(item_admin.get_queryset(req_super).count(), 3)

    def test_admin_owner_views_render(self):
        from .management.commands.seed_demo import grant_owner_permissions
        grant_owner_permissions(self.owner_a)

        self.client.force_login(self.owner_a)
        self.assertEqual(self.client.get('/admin/menu/menuitem/').status_code, 200)
        self.assertEqual(self.client.get(f'/admin/menu/menuitem/{self.item_a.id}/change/').status_code, 200)
        self.assertEqual(self.client.get('/admin/menu/tag/').status_code, 200)
        self.assertEqual(self.client.get(f'/admin/menu/tag/{self.tag_a.id}/change/').status_code, 200)
        self.assertEqual(self.client.get(f'/admin/menu/category/{self.cat_a.id}/change/').status_code, 200)
        self.assertEqual(self.client.get(f'/admin/menu/venue/{self.venue_a.id}/change/').status_code, 200)
        # Чужое блюдо и чужая метка не должны открываться
        other_resp = self.client.get(f'/admin/menu/menuitem/{self.item_b.id}/change/')
        self.assertIn(other_resp.status_code, (302, 403, 404))
        other_tag_resp = self.client.get(f'/admin/menu/tag/{self.tag_b.id}/change/')
        self.assertIn(other_tag_resp.status_code, (302, 403, 404))

        # Проверка фильтрации many-to-many tags в админке владельца
        req = self.factory.get('/admin/')
        req.user = self.owner_a
        tag_admin = TagAdmin(Tag, self.site)
        owner_tag_ids = set(tag_admin.get_queryset(req).values_list('id', flat=True))
        self.assertIn(self.tag_a.id, owner_tag_ids)
        self.assertNotIn(self.tag_b.id, owner_tag_ids)
        item_admin = MenuItemAdmin(MenuItem, self.site)
        tags_field = item_admin.formfield_for_manytomany(MenuItem._meta.get_field('tags'), req)
        field_tag_ids = set(tags_field.queryset.values_list('id', flat=True))
        self.assertIn(self.tag_a.id, field_tag_ids)
        self.assertNotIn(self.tag_b.id, field_tag_ids)

    def test_image_auto_compress_to_webp(self):
        img = Image.new('RGB', (1600, 1200), color='orange')
        buf = BytesIO()
        img.save(buf, format='JPEG')
        buf.seek(0)

        uploaded = SimpleUploadedFile('big_photo.jpg', buf.read(), content_type='image/jpeg')
        item = MenuItem.objects.create(
            venue=self.venue_a,
            category=self.cat_a,
            name='Круассан',
            price=Decimal('190.00'),
            image=uploaded,
        )
        self.assertTrue(item.image.name.endswith('.webp'))
        with Image.open(item.image.path) as saved:
            self.assertLessEqual(max(saved.width, saved.height), 1000)
        item.image.delete(save=False)

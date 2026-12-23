from decimal import Decimal
import html

from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import ItemAddon, ItemSize, MenuItem, Order, OrderItem, Tag, Venue
from .serializers import (
    CategorySerializer,
    MenuItemSerializer,
    OrderCreateSerializer,
    TagSerializer,
    VenueDetailSerializer,
    VenueSummarySerializer,
    WaiterCallSerializer,
)
from .telegram import send_telegram_message


def format_rub(amount: Decimal) -> str:
    val = int(amount) if amount == int(amount) else f'{amount:.2f}'
    return f'{val} ₽'


class VenueListView(APIView):
    """Список активных заведений для главной страницы каталога."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        venues = Venue.objects.filter(is_active=True).order_by('id')
        serializer = VenueSummarySerializer(venues, many=True, context={'request': request})
        return Response(serializer.data)


class VenueMenuView(APIView):
    """Конфиг заведения, категории и позиции меню."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request, slug):
        venue = get_object_or_404(Venue, slug=slug, is_active=True)
        categories = venue.categories.all().order_by('sort_order', 'id')
        active_tags_qs = venue.tags.filter(is_active=True).order_by('sort_order', 'id')
        items = (
            venue.items.select_related('category')
            .prefetch_related(
                'sizes',
                'addons',
                Prefetch('tags', queryset=active_tags_qs),
            )
            .order_by('sort_order', 'id')
        )
        return Response({
            'venue': VenueDetailSerializer(venue, context={'request': request}).data,
            'categories': CategorySerializer(categories, many=True).data,
            'tags': TagSerializer(active_tags_qs, many=True).data,
            'items': MenuItemSerializer(items, many=True, context={'request': request}).data,
        })


class VenueOrderCreateView(APIView):
    """Создание заказа с серверным пересчётом цен и отправкой уведомления в Telegram."""
    authentication_classes = []
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request, slug):
        venue = get_object_or_404(Venue, slug=slug, is_active=True)
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        mode = data['mode']
        if mode == Order.MODE_TAKEAWAY and not venue.enable_takeaway:
            return Response(
                {'detail': 'Заказ навынос недоступен для этого заведения.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        table_number = data['table_number'].strip()
        pickup_time = data['pickup_time'].strip()

        if mode == Order.MODE_DINE_IN and not table_number:
            return Response(
                {'detail': 'Укажите номер столика.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        total_price = Decimal('0.00')
        prepared_items = []

        for entry in data['items']:
            item = get_object_or_404(MenuItem, pk=entry['item_id'], venue=venue)
            if not item.in_stock:
                return Response(
                    {'detail': f'Позиция «{item.name}» сейчас в стоп-листе.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            unit_price = item.price
            size_label = ''

            size_id = entry.get('size_id')
            if size_id is not None:
                size = get_object_or_404(ItemSize, pk=size_id, item=item)
                unit_price += size.price_delta
                size_label = size.label

            addon_labels = []
            addon_ids = entry.get('addon_ids') or []
            if addon_ids:
                addons = list(ItemAddon.objects.filter(pk__in=addon_ids, item=item))
                if len(addons) != len(set(addon_ids)):
                    return Response(
                        {'detail': f'Некорректная добавка для позиции «{item.name}».'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                for addon in addons:
                    unit_price += addon.price
                    addon_labels.append(addon.label)

            quantity = entry['quantity']
            line_total = unit_price * quantity
            total_price += line_total

            prepared_items.append({
                'menu_item': item,
                'item_name': item.name,
                'size_label': size_label,
                'addons_summary': ', '.join(addon_labels),
                'quantity': quantity,
                'unit_price': unit_price,
                'line_total': line_total,
                'comment': entry.get('comment', '').strip(),
            })

        existing_count = Order.objects.filter(venue=venue).count()
        order_number = f'{existing_count + 101}'

        order = Order.objects.create(
            venue=venue,
            order_number=order_number,
            mode=mode,
            table_number=table_number if mode == Order.MODE_DINE_IN else '',
            pickup_time=pickup_time if mode == Order.MODE_TAKEAWAY else '',
            customer_name=data['customer_name'].strip(),
            customer_phone=data['customer_phone'].strip(),
            total_price=total_price,
        )

        OrderItem.objects.bulk_create([
            OrderItem(order=order, **item_data) for item_data in prepared_items
        ])

        mode_label = f'🍽️ В зале (Стол №{html.escape(table_number)})' if mode == Order.MODE_DINE_IN else (
            f'🛍️ Навынос{f" к {html.escape(pickup_time)}" if pickup_time else ""}'
        )
        lines = [
            f'<b>Новый заказ #{order.order_number}</b> — {html.escape(venue.name)}',
            mode_label,
        ]
        if order.customer_name or order.customer_phone:
            guest_parts = [p for p in [html.escape(order.customer_name), html.escape(order.customer_phone)] if p]
            lines.append(f'👤 Гость: {", ".join(guest_parts)}')

        lines.append('')
        for p in prepared_items:
            desc = f'• {html.escape(p["item_name"])}'
            if p['size_label']:
                desc += f' ({html.escape(p["size_label"])})'
            desc += f' × {p["quantity"]} — {format_rub(p["line_total"])}'
            lines.append(desc)
            if p['addons_summary']:
                lines.append(f'  <i>+ {html.escape(p["addons_summary"])}</i>')
            if p['comment']:
                lines.append(f'  <i>💬 {html.escape(p["comment"])}</i>')

        lines.append('')
        lines.append(f'<b>Итого: {format_rub(total_price)}</b>')

        demo_telegram = send_telegram_message(venue.telegram_chat_id, '\n'.join(lines))

        return Response(
            {
                'order_number': order.order_number,
                'total_price': float(total_price),
                'demo_telegram': demo_telegram,
            },
            status=status.HTTP_201_CREATED,
        )


class VenueWaiterCallView(APIView):
    """Вызов официанта к столику."""
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, slug):
        venue = get_object_or_404(Venue, slug=slug, is_active=True)
        if not venue.enable_waiter_call:
            return Response(
                {'detail': 'Вызов официанта отключён для этого заведения.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = WaiterCallSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        table = serializer.validated_data['table'].strip() or 'не указан'

        message = (
            f'🔔 <b>Вызов официанта</b> — {html.escape(venue.name)}\n'
            f'Стол: <b>{html.escape(table)}</b>'
        )
        demo_telegram = send_telegram_message(venue.telegram_chat_id, message)

        return Response(
            {'ok': True, 'table': table, 'demo_telegram': demo_telegram},
            status=status.HTTP_200_OK,
        )

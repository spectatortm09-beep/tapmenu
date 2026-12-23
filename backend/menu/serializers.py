import re
from rest_framework import serializers
from .models import Category, ItemAddon, ItemSize, MenuItem, Tag, Venue

TABLE_NUMBER_RE = re.compile(r'^[0-9A-Za-zА-Яа-яЁё\- ]{1,20}$')


def validate_table_value(value: str) -> str:
    cleaned = (value or '').strip()
    if cleaned and not TABLE_NUMBER_RE.match(cleaned):
        raise serializers.ValidationError('Некорректный номер столика (допустимы только цифры, буквы и дефис).')
    return cleaned


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ('id', 'name', 'emoji', 'color')


class ItemSizeSerializer(serializers.ModelSerializer):
    price_delta = serializers.FloatField()

    class Meta:
        model = ItemSize
        fields = ('id', 'label', 'price_delta')


class ItemAddonSerializer(serializers.ModelSerializer):
    price = serializers.FloatField()

    class Meta:
        model = ItemAddon
        fields = ('id', 'label', 'price')


class MenuItemSerializer(serializers.ModelSerializer):
    price = serializers.FloatField()
    image = serializers.SerializerMethodField()
    sizes = ItemSizeSerializer(many=True, read_only=True)
    addons = ItemAddonSerializer(many=True, read_only=True)
    tags = TagSerializer(many=True, read_only=True)

    class Meta:
        model = MenuItem
        fields = (
            'id',
            'category_id',
            'name',
            'description',
            'weight',
            'price',
            'image',
            'emoji_placeholder',
            'in_stock',
            'is_hit',
            'is_new',
            'is_spicy',
            'is_veg',
            'tags',
            'sort_order',
            'sizes',
            'addons',
        )

    def get_image(self, obj):
        if not obj.image:
            return None
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.image.url)
        return obj.image.url


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'sort_order')


class VenueSummarySerializer(serializers.ModelSerializer):
    logo = serializers.SerializerMethodField()
    work_hours = serializers.SerializerMethodField()
    work_days = serializers.SerializerMethodField()
    work_open = serializers.SerializerMethodField()
    work_close = serializers.SerializerMethodField()
    work_status_text = serializers.SerializerMethodField()
    is_open_now = serializers.BooleanField(read_only=True, allow_null=True)

    class Meta:
        model = Venue
        fields = (
            'id',
            'name',
            'slug',
            'icon_emoji',
            'logo',
            'description_short',
            'work_hours',
            'work_days',
            'work_open',
            'work_close',
            'work_status_text',
            'is_open_now',
            'theme',
            'layout',
            'accent_color',
        )

    def get_logo(self, obj):
        if not obj.logo:
            return None
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.logo.url)
        return obj.logo.url

    def get_work_hours(self, obj):
        return obj.work_hours_display

    def get_work_days(self, obj):
        return obj.work_days_display

    def get_work_status_text(self, obj):
        return obj.work_status_text

    def get_work_open(self, obj):
        return f'{obj.work_open:%H:%M}' if obj.work_open else None

    def get_work_close(self, obj):
        return f'{obj.work_close:%H:%M}' if obj.work_close else None


class VenueDetailSerializer(VenueSummarySerializer):
    class Meta(VenueSummarySerializer.Meta):
        fields = VenueSummarySerializer.Meta.fields + (
            'wifi_ssid',
            'wifi_password',
            'yandex_maps_url',
            'gis_url',
            'enable_takeaway',
            'enable_waiter_call',
            'enable_wifi',
            'enable_reviews',
        )


class OrderItemInputSerializer(serializers.Serializer):
    item_id = serializers.IntegerField()
    size_id = serializers.IntegerField(required=False, allow_null=True)
    addon_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        default=list,
    )
    quantity = serializers.IntegerField(min_value=1, max_value=99)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=300, default='')


class OrderCreateSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=['dine_in', 'takeaway'], default='dine_in')
    table_number = serializers.CharField(required=False, allow_blank=True, max_length=20, default='')
    pickup_time = serializers.CharField(required=False, allow_blank=True, max_length=40, default='')
    customer_name = serializers.CharField(required=False, allow_blank=True, max_length=100, default='')
    customer_phone = serializers.CharField(required=False, allow_blank=True, max_length=30, default='')
    items = OrderItemInputSerializer(many=True, min_length=1)

    def validate_table_number(self, value):
        return validate_table_value(value)


class WaiterCallSerializer(serializers.Serializer):
    table = serializers.CharField(required=False, allow_blank=True, max_length=20, default='')

    def validate_table(self, value):
        return validate_table_value(value)

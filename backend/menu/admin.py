from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from unfold.admin import ModelAdmin, TabularInline

from .models import Category, ItemAddon, ItemSize, MenuItem, Order, OrderItem, Tag, Venue, VenueUserProfile


def get_user_venue(user):
    if user.is_superuser:
        return None
    profile = getattr(user, 'venue_profile', None)
    return profile.venue if profile else None


class VenueIsolationMixin:
    """Изолирует объекты админки по заведению владельца."""

    venue_lookup = 'venue'

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        venue = get_user_venue(request.user)
        if not venue:
            return qs.none()
        return qs.filter(**{self.venue_lookup: venue})

    def save_model(self, request, obj, form, change):
        if not request.user.is_superuser:
            venue = get_user_venue(request.user)
            if venue and hasattr(obj, 'venue_id'):
                obj.venue = venue
        super().save_model(request, obj, form, change)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if not request.user.is_superuser:
            venue = get_user_venue(request.user)
            if venue:
                if db_field.name == 'venue':
                    kwargs['queryset'] = Venue.objects.filter(pk=venue.pk)
                elif db_field.name == 'category':
                    kwargs['queryset'] = Category.objects.filter(venue=venue)
            else:
                if db_field.name in ('venue', 'category'):
                    kwargs['queryset'] = db_field.related_model.objects.none()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        if not request.user.is_superuser:
            venue = get_user_venue(request.user)
            if db_field.name == 'tags':
                kwargs['queryset'] = Tag.objects.filter(venue=venue) if venue else Tag.objects.none()
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def _owns_object(self, request, obj):
        if request.user.is_superuser:
            return True
        if obj is None:
            return get_user_venue(request.user) is not None
        venue = get_user_venue(request.user)
        if not venue:
            return False
        if isinstance(obj, Venue):
            return obj.pk == venue.pk
        return getattr(obj, 'venue_id', None) == venue.pk

    def has_view_permission(self, request, obj=None):
        if not super().has_view_permission(request, obj):
            return False
        return self._owns_object(request, obj)

    def has_change_permission(self, request, obj=None):
        if not super().has_change_permission(request, obj):
            return False
        return self._owns_object(request, obj)

    def has_delete_permission(self, request, obj=None):
        if not super().has_delete_permission(request, obj):
            return False
        return self._owns_object(request, obj)


@admin.register(Venue)
class VenueAdmin(VenueIsolationMixin, ModelAdmin):
    list_display = ('name', 'slug', 'work_hours_label', 'theme', 'layout', 'is_active')
    list_filter = ('theme', 'layout', 'is_active')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

    fieldsets = (
        ('Основное', {
            'fields': (
                'name',
                'slug',
                'icon_emoji',
                'logo',
                'description_short',
                'is_active',
            ),
        }),
        ('График работы', {
            'fields': (
                ('work_open', 'work_close'),
                ('work_mon', 'work_tue', 'work_wed', 'work_thu', 'work_fri', 'work_sat', 'work_sun'),
            ),
        }),
        ('Внешний вид', {
            'fields': ('theme', 'layout', 'accent_color'),
        }),
        ('Сервис и интеграции', {
            'fields': ('telegram_chat_id', 'wifi_ssid', 'wifi_password', 'yandex_maps_url', 'gis_url'),
        }),
        ('Флажки функций', {
            'fields': ('enable_takeaway', 'enable_waiter_call', 'enable_wifi', 'enable_reviews'),
        }),
    )

    @admin.display(description='Время работы')
    def work_hours_label(self, obj):
        return obj.work_hours_display or '—'

    def get_queryset(self, request):
        qs = admin.ModelAdmin.get_queryset(self, request)
        if request.user.is_superuser:
            return qs
        venue = get_user_venue(request.user)
        if not venue:
            return qs.none()
        return qs.filter(pk=venue.pk)

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(VenueUserProfile)
class VenueUserProfileAdmin(ModelAdmin):
    list_display = ('user', 'venue')
    search_fields = ('user__username', 'venue__name')

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(Category)
class CategoryAdmin(VenueIsolationMixin, ModelAdmin):
    list_display = ('name', 'venue', 'sort_order')
    list_editable = ('sort_order',)
    list_filter = ('venue',)
    search_fields = ('name',)

    def get_exclude(self, request, obj=None):
        if not request.user.is_superuser:
            return ('venue',)
        return ()


@admin.register(Tag)
class TagAdmin(VenueIsolationMixin, ModelAdmin):
    list_display = ('name', 'emoji', 'color', 'is_active', 'venue', 'sort_order')
    list_editable = ('is_active', 'sort_order')
    list_filter = ('venue', 'is_active')
    search_fields = ('name',)

    def get_list_display(self, request):
        if request.user.is_superuser:
            return ('name', 'emoji', 'color', 'is_active', 'venue', 'sort_order')
        return ('name', 'emoji', 'color', 'is_active', 'sort_order')

    def get_list_filter(self, request):
        if request.user.is_superuser:
            return ('venue', 'is_active')
        return ('is_active',)

    def get_exclude(self, request, obj=None):
        if not request.user.is_superuser:
            return ('venue',)
        return ()


class ItemSizeInline(TabularInline):
    model = ItemSize
    extra = 0


class ItemAddonInline(TabularInline):
    model = ItemAddon
    extra = 0


@admin.register(MenuItem)
class MenuItemAdmin(VenueIsolationMixin, ModelAdmin):
    list_display = ('name', 'category', 'venue', 'price', 'in_stock', 'sort_order')
    list_editable = ('price', 'in_stock')
    list_filter = ('venue', 'category', 'in_stock', 'tags')
    search_fields = ('name', 'description')
    inlines = [ItemSizeInline, ItemAddonInline]
    filter_horizontal = ('tags',)

    def get_fieldsets(self, request, obj=None):
        dish_fields = ('venue', 'category', 'name', 'description', 'weight', 'price', 'image', 'emoji_placeholder')
        if not request.user.is_superuser:
            dish_fields = tuple(f for f in dish_fields if f != 'venue')
        return (
            ('Блюдо', {
                'fields': dish_fields,
            }),
            ('Наличие и метки', {
                'fields': ('in_stock', 'tags', 'sort_order'),
            }),
        )

    def get_exclude(self, request, obj=None):
        if not request.user.is_superuser:
            return ('venue',)
        return ()

    def get_list_display(self, request):
        if request.user.is_superuser:
            return ('name', 'category', 'venue', 'price', 'in_stock', 'sort_order')
        return ('name', 'category', 'price', 'in_stock', 'sort_order')

    def get_list_filter(self, request):
        if request.user.is_superuser:
            return ('venue', 'category', 'in_stock', 'tags')
        return ('category', 'in_stock', 'tags')


class OrderItemInline(TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('item_name', 'size_label', 'addons_summary', 'quantity', 'unit_price', 'line_total', 'comment')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(VenueIsolationMixin, ModelAdmin):
    list_display = ('order_number', 'venue', 'mode', 'table_number', 'total_price', 'customer_name', 'created_at')
    list_filter = ('venue', 'mode', 'created_at')
    search_fields = ('order_number', 'customer_name', 'customer_phone', 'table_number')
    readonly_fields = (
        'venue', 'order_number', 'mode', 'table_number', 'pickup_time',
        'customer_name', 'customer_phone', 'total_price', 'created_at',
    )
    inlines = [OrderItemInline]

    def has_add_permission(self, request):
        return False

    def get_list_filter(self, request):
        if request.user.is_superuser:
            return ('venue', 'mode', 'created_at')
        return ('mode', 'created_at')


admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin, ModelAdmin):
    def has_module_permission(self, request):
        return request.user.is_superuser

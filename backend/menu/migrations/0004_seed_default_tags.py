from django.db import migrations


DEFAULT_TAGS = [
    ('Хит', '🔥', '#E8412C', 1, 'is_hit'),
    ('Новинка', '✨', '#C26D44', 2, 'is_new'),
    ('Острое', '🌶️', '#D93025', 3, 'is_spicy'),
    ('Без мяса', '🥬', '#2E7D32', 4, 'is_veg'),
]


def forwards(apps, schema_editor):
    Venue = apps.get_model('menu', 'Venue')
    Tag = apps.get_model('menu', 'Tag')
    MenuItem = apps.get_model('menu', 'MenuItem')

    for venue in Venue.objects.all():
        for name, emoji, color, sort_order, flag_field in DEFAULT_TAGS:
            tag, _ = Tag.objects.get_or_create(
                venue=venue,
                name=name,
                defaults={
                    'emoji': emoji,
                    'color': color,
                    'sort_order': sort_order,
                    'is_active': True,
                },
            )
            for item in MenuItem.objects.filter(venue=venue, **{flag_field: True}):
                item.tags.add(tag)


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ('menu', '0003_tag_is_active'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

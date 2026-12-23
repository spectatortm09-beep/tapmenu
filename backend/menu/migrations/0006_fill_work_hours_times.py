import re
from datetime import time
from django.db import migrations


RANGE_RE = re.compile(r'(\d{1,2}):(\d{2})\s*[–—\-]\s*(\d{1,2}):(\d{2})')
UNTIL_RE = re.compile(r'до\s+(\d{1,2}):(\d{2})', re.IGNORECASE)


def forwards(apps, schema_editor):
    Venue = apps.get_model('menu', 'Venue')
    for venue in Venue.objects.all():
        text = venue.work_hours or ''
        m_range = RANGE_RE.search(text)
        m_until = UNTIL_RE.search(text)
        if m_range:
            h1, m1, h2, m2 = map(int, m_range.groups())
            venue.work_open = time(h1 % 24, m1 % 60)
            venue.work_close = time(h2 % 24, m2 % 60)
        elif m_until:
            h2, m2 = map(int, m_until.groups())
            venue.work_open = time(17, 0) if h2 <= 6 else time(9, 0)
            venue.work_close = time(h2 % 24, m2 % 60)
        else:
            if not venue.work_open:
                venue.work_open = time(9, 0)
            if not venue.work_close:
                venue.work_close = time(22, 0)
        venue.work_hours = f'с {venue.work_open:%H:%M} по {venue.work_close:%H:%M}'
        venue.save(update_fields=['work_open', 'work_close', 'work_hours'])


def backwards(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ('menu', '0005_venue_work_close_venue_work_open_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]

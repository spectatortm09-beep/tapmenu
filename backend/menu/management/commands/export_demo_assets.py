import json
import shutil
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from menu.models import Venue


class Command(BaseCommand):
    help = 'Экспортирует текущие логотипы и фото демо-заведений в backend/demo_assets/ для хранения в Git.'

    def handle(self, *args, **options):
        assets_dir = Path(settings.BASE_DIR) / 'demo_assets'
        logos_dir = assets_dir / 'logos'
        items_dir = assets_dir / 'items'
        logos_dir.mkdir(parents=True, exist_ok=True)
        items_dir.mkdir(parents=True, exist_ok=True)

        manifest = {'logos': {}, 'items': {}}
        exported_logos = 0
        exported_items = 0

        for venue in Venue.objects.all().order_by('id'):
            if venue.logo and Path(venue.logo.path).exists():
                ext = Path(venue.logo.path).suffix or '.webp'
                target_name = f'{venue.slug}{ext}'
                shutil.copy2(venue.logo.path, logos_dir / target_name)
                manifest['logos'][venue.slug] = f'logos/{target_name}'
                exported_logos += 1

            for item in venue.items.all().order_by('id'):
                if item.image and Path(item.image.path).exists():
                    ext = Path(item.image.path).suffix or '.webp'
                    target_name = f'{venue.slug}_{item.id}{ext}'
                    shutil.copy2(item.image.path, items_dir / target_name)
                    manifest['items'].setdefault(venue.slug, {})[item.name] = f'items/{target_name}'
                    exported_items += 1

        manifest_path = assets_dir / 'manifest.json'
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding='utf-8',
        )

        self.stdout.write(
            self.style.SUCCESS(
                f'Готово: экспортировано {exported_logos} логотипов и {exported_items} фото в {assets_dir}'
            )
        )

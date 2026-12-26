from pathlib import Path

from django.conf import settings

_BANNER_SUFFIXES = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}


def get_hero_banner_static_paths():
    banners_dir = Path(settings.BASE_DIR) / 'atlasshop' / 'static' / 'images' / 'banners'
    if not banners_dir.is_dir():
        return []

    names = sorted(
        (entry.name for entry in banners_dir.iterdir() if entry.is_file() and entry.suffix.lower() in _BANNER_SUFFIXES),
        key=lambda name: (name != '1.jpg', name),
    )
    return [f'images/banners/{name}' for name in names]
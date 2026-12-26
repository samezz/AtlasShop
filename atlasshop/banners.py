from pathlib import Path

from django.conf import settings

_BANNER_SUFFIXES = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}


def get_hero_banner_static_paths():
    """Paths relative to static root (for {% static %})."""
    banners_dir = Path(settings.BASE_DIR) / 'atlasshop' / 'static' / 'images' / 'banners'
    if not banners_dir.is_dir():
        return ['images/banners/1.jpg']

    names = [
        entry.name
        for entry in banners_dir.iterdir()
        if entry.is_file() and entry.suffix.lower() in _BANNER_SUFFIXES
    ]
    if not names:
        return ['images/banners/1.jpg']

    if '1.jpg' in names:
        names.remove('1.jpg')
        names.sort()
        names.insert(0, '1.jpg')
    else:
        names.sort()

    return [f'images/banners/{name}' for name in names]
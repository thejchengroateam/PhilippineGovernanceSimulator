"""Icon names used by the HUD.

The font is Material Icons Outlined (Apache-2.0), bundled at
``ui/assets/MaterialIconsOutlined-Regular.otf``. Glyphs are addressed by their
codepoints from the icon font's codepoint map.
"""

from __future__ import annotations

from pathlib import Path

ICON_FONT_PATH = (
    Path(__file__).resolve().parent
    / "assets"
    / "MaterialIconsOutlined-Regular.otf"
)

ICON_GLYPHS: dict[str, str] = {
    "account_balance": "\ue84f",
    "add": "\ue145",
    "approval": "\ue8dc",
    "arrow_back": "\ue5c4",
    "arrow_forward": "\ue5c8",
    "audit": "\uf0c5",
    "bolt": "\uea0b",
    "calendar": "\ue935",
    "cash": "\ue850",
    "check": "\ue5ca",
    "chevron_left": "\ue5cb",
    "chevron_right": "\ue5cc",
    "cloud_download": "\ue2c0",
    "cloudy": "\ue2bd",
    "construction": "\uea3c",
    "delete": "\ue872",
    "disaster": "\uf083",
    "display": "\ue30c",
    "download": "\uf090",
    "eco": "\uea35",
    "edit": "\ue3c9",
    "exit": "\ue879",
    "expand": "\ue5cf",
    "fact_check": "\uf0c5",
    "file_download": "\ue2c4",
    "file_open": "\ueaf3",
    "file_upload": "\ue2c6",
    "finance": "\uef63",
    "folder_open": "\ue2c8",
    "food": "\ue8cb",
    "grid": "\ue9b0",
    "gavel": "\ue90e",
    "groups": "\uf233",
    "health": "\ue548",
    "health_services": "\ue1d5",
    "history": "\ue889",
    "home": "\ue88a",
    "hourglass": "\uea5c",
    "info": "\ue88e",
    "keyboard": "\ue312",
    "language": "\ue894",
    "legislative": "\ue90e",
    "location": "\ue0c8",
    "location_city": "\ue7f1",
    "map": "\ue55b",
    "menu": "\ue5d2",
    "menu_book": "\uea19",
    "partly_cloudy": "\ue42d",
    "pause": "\ue1a2",
    "person": "\ue7fd",
    "play": "\ue037",
    "population": "\uf233",
    "public": "\ue80b",
    "refresh": "\ue5d5",
    "remove": "\ue15b",
    "reset": "\uf053",
    "save": "\ue161",
    "settings": "\ue8b8",
    "shield": "\ue9e0",
    "shuffle": "\ue043",
    "speed": "\ue9e4",
    "sunny": "\ue430",
    "telecom": "\uebba",
    "thumb_up": "\ue8dc",
    "trash": "\ue872",
    "tune": "\ue429",
    "umbrella": "\uf1ad",
    "upload_file": "\ue9fc",
    "visibility": "\ue8f4",
    "water": "\uf084",
    "water_drop": "\ue798",
    "warning": "\uf083",
}

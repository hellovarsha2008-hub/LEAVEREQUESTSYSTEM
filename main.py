"""
main.py
=======
Entry point for the College Leave Request Processing & Approval System (Kivy + KivyMD).
Works on both Desktop (portrait phone preview) and Android APK (Buildozer).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from kivy.core.window import Window
from kivy.lang import Builder
from kivy.utils import platform
from kivymd.app import MDApp

from db.database import LeaveDatabase
from models.entities import User
from seed import seed_database
from services.leave_service import LeaveService
import ui.screens  # noqa: F401  (registers Screen classes for Builder.load_file)

# Use a phone-sized portrait window when testing on Desktop
if platform not in ("android", "ios"):
    Window.size = (390, 780)


class LeavePortalApp(MDApp):
    """Main KivyMD Application class."""

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.current_user: Optional[User] = None
        self.previous_screen: str = "login"
        self.db: Optional[LeaveDatabase] = None
        self.service: Optional[LeaveService] = None

    def build(self):
        self.title = "College Leave Portal"
        self.theme_cls.primary_palette = "Blue"
        self.theme_cls.accent_palette = "DeepOrange"
        self.theme_cls.theme_style = "Light"

        # Store SQLite inside Android's writable user_data_dir on phone
        db_dir = Path(self.user_data_dir) if platform == "android" else Path(__file__).parent
        db_dir.mkdir(parents=True, exist_ok=True)
        self.db = LeaveDatabase(db_dir / "leave_app.db")
        seed_database(self.db)
        self.service = LeaveService(self.db)

        kv_path = Path(__file__).parent / "ui" / "app.kv"
        return Builder.load_file(str(kv_path))


if __name__ == "__main__":
    LeavePortalApp().run()

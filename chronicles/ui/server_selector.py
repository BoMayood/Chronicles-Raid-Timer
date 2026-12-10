"""First-launch and on-demand game server timezone selection dialog."""

from __future__ import annotations

import time
from datetime import datetime
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QIcon
from PyQt6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from chronicles.server_regions import (
    DEFAULT_SERVER_REGION,
    SERVER_REGIONS,
    get_server_tzinfo,
)
from chronicles.themes import THEMES, ThemeSpec
from chronicles.ui.svg_icons import render_svg_pixmap


class ServerSelectDialog(QDialog):
    """Glassmorphic dialog prompting the player to pick their game server location."""

    def __init__(
        self,
        theme: Optional[ThemeSpec] = None,
        current_region: str = DEFAULT_SERVER_REGION,
        first_run: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self.theme: ThemeSpec = theme or THEMES["Obsidian Gold"]
        self.selected_region: str = current_region or DEFAULT_SERVER_REGION
        self._first_run = first_run
        self._buttons: dict[str, QPushButton] = {}

        self.setWindowTitle("Chronicles Raid Timer — Select Game Server")
        self.setFixedSize(560, 480)
        self.setModal(True)

        self._build_ui()
        self._select(self.selected_region)

    def _build_ui(self) -> None:
        t = self.theme
        self.setStyleSheet(
            f"""
            QDialog {{
                background: {t.bg_primary};
                color: {t.text_primary};
                font-family: 'Segoe UI';
            }}
            QLabel {{
                background: transparent;
                color: {t.text_secondary};
            }}
            QFrame[role="server_panel"] {{
                background: {t.card_bg};
                border: 1px solid {t.border_subtle};
                border-radius: 10px;
            }}
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        # Header
        hdr = QHBoxLayout()
        hdr.setSpacing(12)
        icon_lbl = QLabel()
        icon_lbl.setFixedSize(36, 36)
        icon_lbl.setPixmap(render_svg_pixmap("crest", 34, t.accent_primary, t.accent_secondary))
        hdr.addWidget(icon_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("Select Your Game Server Region")
        title.setFont(QFont("Segoe UI", 14, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {t.accent_primary};")
        title_col.addWidget(title)

        sub_txt = (
            "Raid times now follow each server's local timezone instead of UTC. Pick your server below:"
        )
        sub = QLabel(sub_txt)
        sub.setFont(QFont("Segoe UI", 9))
        sub.setWordWrap(True)
        title_col.addWidget(sub)
        hdr.addLayout(title_col, 1)
        root.addLayout(hdr)

        # Grouped Server Grid
        panel = QFrame()
        panel.setProperty("role", "server_panel")
        p_lay = QVBoxLayout(panel)
        p_lay.setContentsMargins(14, 12, 14, 12)
        p_lay.setSpacing(10)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)

        self._btn_group = QButtonGroup(self)
        self._btn_group.setExclusive(True)

        now_ts = time.time()
        regions = [r for r in SERVER_REGIONS if r.id != "utc"]
        for idx, reg in enumerate(regions):
            srv_dt = datetime.fromtimestamp(now_ts, tz=get_server_tzinfo(reg.id))
            tz_abbr = srv_dt.tzname() or reg.short_code
            srv_clock = srv_dt.strftime("%I:%M %p").lstrip("0")

            btn = QPushButton(f"{reg.label}\nServer Time: {srv_clock} ({tz_abbr})")
            btn.setCheckable(True)
            btn.setMinimumHeight(52)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                f"""
                QPushButton {{
                    background: {t.bg_elevated};
                    color: {t.text_primary};
                    border: 1px solid {t.border_subtle};
                    border-radius: 8px;
                    padding: 6px 12px;
                    text-align: left;
                    font-family: 'Segoe UI';
                    font-size: 11px;
                }}
                QPushButton:hover {{
                    border: 1px solid {t.accent_secondary};
                    background: {t.card_hover};
                }}
                QPushButton:checked {{
                    background: {t.card_hover};
                    border: 1.8px solid {t.accent_primary};
                    color: {t.accent_primary};
                    font-weight: bold;
                }}
                """
            )
            btn.clicked.connect(lambda _c, rid=reg.id: self._select(rid))
            self._btn_group.addButton(btn)
            self._buttons[reg.id] = btn
            r, c = divmod(idx, 2)
            grid.addWidget(btn, r, c)

        p_lay.addLayout(grid)

        hint = QLabel(
            "All built-in raids (Crimson Rift, Celtak, Karshid) convert automatically to your PC clock. "
            "You can switch servers anytime from Command Center or the HUD right-click menu."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {t.text_muted}; font-size: 10px;")
        p_lay.addWidget(hint)
        root.addWidget(panel, 1)

        # Footer buttons
        footer = QHBoxLayout()
        footer.addStretch(1)
        if not self._first_run:
            cancel_btn = QPushButton("Cancel")
            cancel_btn.setFixedHeight(34)
            cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            cancel_btn.setStyleSheet(
                f"background: {t.bg_elevated}; color: {t.text_secondary}; "
                f"border: 1px solid {t.border_subtle}; border-radius: 7px; padding: 0 16px; font-weight: bold;"
            )
            cancel_btn.clicked.connect(self.reject)
            footer.addWidget(cancel_btn)

        confirm_lbl = "Confirm && Launch" if self._first_run else "Save Server"
        ok_btn = QPushButton(confirm_lbl)
        ok_btn.setFixedHeight(34)
        ok_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        ok_btn.setStyleSheet(
            f"background: {t.accent_primary}; color: #0B0E14; border: none; "
            f"border-radius: 7px; padding: 0 20px; font-weight: bold;"
        )
        ok_btn.clicked.connect(self.accept)
        footer.addWidget(ok_btn)
        root.addLayout(footer)

    def _select(self, region_id: str) -> None:
        if region_id in self._buttons:
            self.selected_region = region_id
            self._buttons[region_id].setChecked(True)
        elif DEFAULT_SERVER_REGION in self._buttons:
            self.selected_region = DEFAULT_SERVER_REGION
            self._buttons[DEFAULT_SERVER_REGION].setChecked(True)

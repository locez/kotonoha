"""Interactive controls rendered inside the lyrics overlay."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Protocol

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QHBoxLayout, QToolButton, QWidget

from ...display.offsets import TRACK_OFFSET_STEP_MS
from ...icons import earlier_icon, later_icon, lock_icon, search_icon, settings_icon
from ...strings import Translator

if TYPE_CHECKING:
    from .window import LyricsOverlay

CONTROL_ICON_COLOR = "#9AA0A6"
OFFSET_REPEAT_DELAY_MS = 350
OFFSET_REPEAT_INTERVAL_MS = 80

OffsetDirection = Literal[-1, 1]


@dataclass(frozen=True, slots=True)
class OffsetRepeatStage:
    """Map an active auto-repeat tick threshold to one offset step size."""

    min_ticks: int
    step_ms: int

    def __post_init__(self) -> None:
        """Validate positive integer bounds for tick thresholds and steps."""
        if isinstance(self.min_ticks, bool) or not isinstance(self.min_ticks, int) or self.min_ticks < 1:
            raise ValueError("offset repeat stage min_ticks must be an integer >= 1")
        if isinstance(self.step_ms, bool) or not isinstance(self.step_ms, int) or self.step_ms <= 0:
            raise ValueError("offset repeat stage step_ms must be a positive integer")


# Ramps smoothly at the 80 ms repeat interval from fine 100 ms steps up to 5 s
# steps for large offsets (e.g., long MV or live intros) while keeping taps fine.
OFFSET_REPEAT_STAGES: tuple[OffsetRepeatStage, ...] = (
    OffsetRepeatStage(min_ticks=1, step_ms=100),
    OffsetRepeatStage(min_ticks=11, step_ms=200),
    OffsetRepeatStage(min_ticks=23, step_ms=500),
    OffsetRepeatStage(min_ticks=39, step_ms=1_000),
    OffsetRepeatStage(min_ticks=59, step_ms=2_000),
    OffsetRepeatStage(min_ticks=84, step_ms=5_000),
)


class OffsetRepeatAccelerator:
    """Track held offset buttons and ramp step sizes while preventing release overshoot.

    Qt's ``QAbstractButton`` auto-repeat emits ``released(isDown=True)``,
    ``clicked(isDown=True)``, and ``pressed(isDown=True)`` on each tick, followed
    by ``released(isDown=False)`` and ``clicked(isDown=False)`` when released
    inside the button (or only ``released(isDown=False)`` when released outside).
    Tracking press/release transitions lets single taps stay at ``base_step_ms``,
    accelerates continuous holds, and stops cleanly when the pointer lifts.
    """

    def __init__(
        self,
        *,
        base_step_ms: int = TRACK_OFFSET_STEP_MS,
        stages: tuple[OffsetRepeatStage, ...] = OFFSET_REPEAT_STAGES,
    ) -> None:
        if isinstance(base_step_ms, bool) or not isinstance(base_step_ms, int) or base_step_ms <= 0:
            raise ValueError("base_step_ms must be a positive integer")
        if not stages:
            raise ValueError("offset repeat accelerator requires at least one stage")
        previous_min = 0
        for stage in stages:
            if not isinstance(stage, OffsetRepeatStage):
                raise TypeError("offset repeat stages must be OffsetRepeatStage values")
            if stage.min_ticks <= previous_min:
                raise ValueError("offset repeat stages must have strictly increasing min_ticks")
            previous_min = stage.min_ticks
        self._base_step_ms = base_step_ms
        self._stages = stages
        # Active hold direction: +1 advances lyrics, -1 delays them, 0 is idle.
        self._direction: Literal[-1, 0, 1] = 0
        # Count of repeating ticks observed in the current uninterrupted hold.
        self._repeat_ticks = 0
        # Direction awaiting its trailing clicked(isDown=False) after a repeating hold.
        self._suppressed_release_direction: Literal[-1, 0, 1] = 0

    def on_press(self, direction: OffsetDirection) -> None:
        """Begin a new press unless Qt is re-emitting pressed during an active hold."""
        if self._direction == direction and self._repeat_ticks > 0:
            return
        self._direction = direction
        self._repeat_ticks = 0
        self._suppressed_release_direction = 0

    def on_release(self, direction: OffsetDirection, *, still_down: bool) -> None:
        """End a hold when the pointer lifts; ignore synthetic auto-repeat releases."""
        if still_down:
            return
        had_repeat = self._direction == direction and self._repeat_ticks > 0
        self._direction = 0
        self._repeat_ticks = 0
        self._suppressed_release_direction = direction if had_repeat else 0

    def consume_step_ms(self, direction: OffsetDirection, *, repeating: bool) -> int | None:
        """Return the step size for one click, or ``None`` for a post-hold release."""
        if repeating:
            if self._direction != direction:
                self._direction = direction
                self._repeat_ticks = 0
            self._suppressed_release_direction = 0
            self._repeat_ticks += 1
            return self._step_for_tick(self._repeat_ticks)
        if self._suppressed_release_direction == direction:
            self._suppressed_release_direction = 0
            return None
        self._suppressed_release_direction = 0
        self._direction = 0
        self._repeat_ticks = 0
        return self._base_step_ms

    def reset(self) -> None:
        """Clear any in-flight hold state after drag suppression, lock, or shutdown."""
        self._direction = 0
        self._repeat_ticks = 0
        self._suppressed_release_direction = 0

    def _step_for_tick(self, ticks: int) -> int:
        step = self._base_step_ms
        for stage in self._stages:
            if ticks >= stage.min_ticks:
                step = stage.step_ms
        return step


CONTROL_BUTTON_STYLE = """
QToolButton {
    background: rgba(255, 255, 255, 28);
    color: rgba(255, 255, 255, 210);
    border: none;
    border-radius: 11px;
    font-size: 13px;
}
QToolButton:hover { background: rgba(255, 255, 255, 60); }
QToolButton:pressed { background: rgba(255, 255, 255, 90); }
"""


class IconFactory(Protocol):
    """Create one monochrome control icon for a requested color."""

    def __call__(self, color: str) -> QIcon:
        """Return an icon rendered with ``color``."""
        ...


class OverlayChromeController:
    """Own construction, icon refresh, and visibility of overlay controls."""

    def __init__(self, overlay: LyricsOverlay, translator: Translator) -> None:
        self._overlay = overlay
        self._translator = translator

    def build(self, container: QWidget) -> QWidget:
        """Build the control bar inside the supplied overlay container."""
        overlay = self._overlay
        overlay._control_bar = QWidget(container)
        bar = QHBoxLayout(overlay._control_bar)
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(6)
        bar.addStretch(1)

        overlay._search_btn = QToolButton(container)
        overlay._search_btn.setFixedSize(22, 22)
        overlay._search_btn.setIconSize(QSize(15, 15))
        overlay._search_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        overlay._search_btn.setStyleSheet(CONTROL_BUTTON_STYLE)
        overlay._search_btn.setToolTip(self._translator.text("overlay.search_lyrics"))
        overlay._search_btn.clicked.connect(overlay._request_lyrics_search)
        bar.addWidget(overlay._search_btn)

        overlay._lock_btn = QToolButton(container)
        overlay._lock_btn.setFixedSize(22, 22)
        overlay._lock_btn.setIconSize(QSize(15, 15))
        overlay._lock_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        overlay._lock_btn.setStyleSheet(CONTROL_BUTTON_STYLE)
        overlay._lock_btn.clicked.connect(overlay._on_lock_clicked)
        bar.addWidget(overlay._lock_btn)

        # The arrows describe the direction the lyrics timing moves along the
        # timeline: the left arrow delays lyrics, while the right arrow advances
        # them. Keep the action-owned fields named for their timing effect.
        overlay._later_btn = self._make_offset_button(container, earlier_icon, "overlay.offset.later")
        overlay._later_btn.pressed.connect(overlay._on_later_pressed)
        overlay._later_btn.released.connect(overlay._on_later_released)
        overlay._later_btn.clicked.connect(overlay._on_later_clicked)
        bar.addWidget(overlay._later_btn)
        overlay._earlier_btn = self._make_offset_button(container, later_icon, "overlay.offset.earlier")
        overlay._earlier_btn.pressed.connect(overlay._on_earlier_pressed)
        overlay._earlier_btn.released.connect(overlay._on_earlier_released)
        overlay._earlier_btn.clicked.connect(overlay._on_earlier_clicked)
        bar.addWidget(overlay._earlier_btn)

        overlay._settings_btn = QToolButton(container)
        overlay._settings_btn.setFixedSize(22, 22)
        overlay._settings_btn.setIconSize(QSize(15, 15))
        overlay._settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        overlay._settings_btn.setStyleSheet(CONTROL_BUTTON_STYLE)
        overlay._settings_btn.setToolTip(self._translator.text("overlay.settings"))
        overlay._settings_btn.clicked.connect(overlay._on_settings_clicked)
        bar.addWidget(overlay._settings_btn)

        overlay._quit_btn = QToolButton(container)
        overlay._quit_btn.setFixedSize(22, 22)
        overlay._quit_btn.setText("×")
        overlay._quit_btn.setStyleSheet(CONTROL_BUTTON_STYLE)
        overlay._quit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        overlay._quit_btn.setToolTip(self._translator.text("overlay.quit"))
        overlay._quit_btn.clicked.connect(overlay._on_quit_clicked)
        bar.addWidget(overlay._quit_btn)
        self.update_icons()
        return overlay._control_bar

    def update_icons(self) -> None:
        """Refresh all control icons after lock state or panel style changes."""
        overlay = self._overlay
        color = self._control_icon_color()
        overlay._search_btn.setIcon(search_icon(color))
        overlay._lock_btn.setIcon(lock_icon(overlay._passthrough, color))
        overlay._lock_btn.setToolTip(
            self._translator.text("overlay.locked")
            if overlay._passthrough
            else self._translator.text("overlay.unlocked")
        )
        overlay._earlier_btn.setIcon(later_icon(color))
        overlay._later_btn.setIcon(earlier_icon(color))
        overlay._settings_btn.setIcon(settings_icon(color))

    def update_track(self, has_track: bool) -> None:
        """Enable lyric search only while the display has a searchable track."""
        self._overlay._search_btn.setEnabled(has_track)

    def update_visibility(self) -> None:
        """Keep a small recovery strip while lyrics remain click-through."""
        overlay = self._overlay
        visible = not overlay._passthrough
        overlay._search_btn.setVisible(visible)
        overlay._earlier_btn.setVisible(visible)
        overlay._later_btn.setVisible(visible)
        overlay._settings_btn.setVisible(visible)
        overlay._quit_btn.setVisible(visible)
        overlay._control_bar.setVisible(True)
        overlay.update()

    def _control_icon_color(self) -> str:
        return "#5F6368" if self._overlay._config.panel_style == "white" else CONTROL_ICON_COLOR

    def _make_offset_button(self, container: QWidget, icon_factory: IconFactory, tooltip_key: str) -> QToolButton:
        button = QToolButton(container)
        button.setFixedSize(22, 22)
        button.setIconSize(QSize(15, 15))
        button.setIcon(icon_factory(CONTROL_ICON_COLOR))
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setStyleSheet(CONTROL_BUTTON_STYLE)
        button.setToolTip(self._translator.text(tooltip_key))
        button.setAutoRepeat(True)
        button.setAutoRepeatDelay(OFFSET_REPEAT_DELAY_MS)
        button.setAutoRepeatInterval(OFFSET_REPEAT_INTERVAL_MS)
        return button


__all__ = [
    "OFFSET_REPEAT_DELAY_MS",
    "OFFSET_REPEAT_INTERVAL_MS",
    "OFFSET_REPEAT_STAGES",
    "OffsetDirection",
    "OffsetRepeatAccelerator",
    "OffsetRepeatStage",
    "OverlayChromeController",
]

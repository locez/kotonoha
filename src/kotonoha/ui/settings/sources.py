"""Source-selection page and its local interactions."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...config import VALID_DISPLAY_SOURCES, VALID_LYRICS_SOURCES, Config
from ...players import PlayerInfo
from ...strings import Translator
from .controls import SettingsWidgets

if TYPE_CHECKING:
    from .dialog import SettingsDialog

_PLAYER_ID_ROLE = Qt.ItemDataRole.UserRole
_PLAYER_RUNNING_ROLE = Qt.ItemDataRole.UserRole + 1
_PLAYER_STATUS_KEYS: dict[str, str] = {
    "playing": "player.status.playing",
    "paused": "player.status.paused",
    "stopped": "player.status.stopped",
}


class SettingsSourcesPageBuilder:
    """Own the player/source controls and source-specific signal handlers."""

    def __init__(
        self,
        dialog: SettingsDialog,
        widgets: SettingsWidgets,
        *,
        on_clear_cache: Callable[[], None],
        on_manage_cache: Callable[[], None],
        on_refresh_players: Callable[[], None],
        translator: Translator,
    ) -> None:
        self._dialog = dialog
        self._widgets = widgets
        self._on_clear_cache = on_clear_cache
        self._on_manage_cache = on_manage_cache
        self._on_refresh_players = on_refresh_players
        self._translator = translator
        self._populating_players = False
        self._players_modified = False
        self._connect_signals()

    def _connect_signals(self) -> None:
        """Connect source controls once; rebuilding a page must not duplicate commands."""
        w = self._widgets
        w.players_list.itemChanged.connect(self._mark_players_modified)
        w.players_list.currentRowChanged.connect(self._update_player_buttons)
        players_model = w.players_list.model()
        if players_model is not None:
            players_model.rowsMoved.connect(self._mark_players_modified)
            players_model.rowsInserted.connect(self._mark_players_modified)
            players_model.rowsRemoved.connect(self._mark_players_modified)
        w.refresh_players.clicked.connect(self.emit_refresh_players)
        w.remove_player.clicked.connect(self.remove_selected_player)
        w.sources_list.itemChanged.connect(self.keep_one_source_checked)
        w.display_sources_list.itemChanged.connect(self.keep_one_display_source_checked)
        w.manage_cache.clicked.connect(self.emit_manage_cache)
        w.clear_cache.clicked.connect(self.emit_clear_cache)

    @property
    def _config(self) -> Config:
        return self._dialog.staged_config

    def build(self) -> QWidget:
        """Build player selection, source ordering, cache, and token controls."""
        t = self._translator.text
        d = self._dialog
        w = self._widgets
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        layout.addWidget(self._hint(t("set.sources_hint")))

        w.players_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        w.players_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        w.players_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        w.players_list.setTextElideMode(Qt.TextElideMode.ElideRight)
        w.players_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        w.players_list.setFixedHeight(124)
        self._players_modified = False
        self._populate_players_list(
            self._config.player_priority,
            self._config.ignored_players,
            d.players,
        )
        w.refresh_players.setText(t("btn.refresh_players"))
        w.remove_player.setText(t("btn.remove_player"))
        layout.addWidget(QLabel(t("set.player")))
        layout.addWidget(self._hint(t("set.player_hint")))
        layout.addWidget(w.players_list)
        layout.addLayout(self._button_row(w.refresh_players, w.remove_player))

        w.sources_list.clear()
        w.sources_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        enabled = self._config.lyrics_sources
        ordered = enabled + [source for source in VALID_LYRICS_SOURCES if source not in enabled]
        for source in ordered:
            item = QListWidgetItem(t(f"src.{source}"))
            item.setData(Qt.ItemDataRole.UserRole, source)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if source in enabled else Qt.CheckState.Unchecked)
            w.sources_list.addItem(item)
        self.keep_one_source_checked()
        layout.addWidget(QLabel(t("set.lyrics_sources")))
        layout.addWidget(w.sources_list)

        w.display_sources_list.clear()
        w.display_sources_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        display_enabled = self._config.display_sources
        display_ordered = display_enabled + [
            source for source in VALID_DISPLAY_SOURCES if source not in display_enabled
        ]
        for source in display_ordered:
            item = QListWidgetItem(t(f"src.display.{source}"))
            item.setData(Qt.ItemDataRole.UserRole, source)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if source in display_enabled else Qt.CheckState.Unchecked
            )
            w.display_sources_list.addItem(item)
        self.keep_one_display_source_checked()
        layout.addWidget(QLabel(t("set.display_sources")))
        layout.addWidget(self._hint(t("set.display_sources_hint")))
        layout.addWidget(w.display_sources_list)

        w.prefer_best.setText(t("set.prefer_best"))
        w.prefer_best.setChecked(self._config.prefer_best_lyrics)
        layout.addWidget(w.prefer_best)
        layout.addWidget(self._hint(t("set.prefer_best_hint")))
        w.fuzzy_match.setText(t("set.fuzzy_match"))
        w.fuzzy_match.setChecked(self._config.fuzzy_match)
        layout.addWidget(w.fuzzy_match)
        layout.addWidget(self._hint(t("set.fuzzy_match_hint")))
        w.cache_enabled.setText(t("set.cache_enabled"))
        w.cache_enabled.setChecked(self._config.cache_enabled)
        layout.addWidget(w.cache_enabled)
        w.manage_cache.setText(t("btn.manage_cache"))
        layout.addWidget(w.manage_cache)

        w.cider_token.setEchoMode(QLineEdit.EchoMode.Password)
        w.cider_token.setClearButtonEnabled(True)
        w.cider_token.setText(self._config.cider_api_token)
        layout.addWidget(QLabel(t("set.cider_token")))
        layout.addWidget(w.cider_token)
        layout.addWidget(self._hint(t("set.cider_token_hint")))
        w.clear_cache.setText(t("btn.clear_cache"))
        layout.addWidget(w.clear_cache)
        return page

    def set_players(self, players: Sequence[PlayerInfo]) -> None:
        """Refresh the MPRIS player list in place while keeping staged order and checks."""
        if self._players_modified:
            priority, ignored = self._read_players_list()
        else:
            priority = list(self._config.player_priority)
            ignored = list(self._config.ignored_players)
        self._populate_players_list(priority, ignored, players)

    def selected_player_policy(self) -> tuple[list[str], list[str]]:
        """Return ``(player_priority, ignored_players)`` without freezing untouched defaults."""
        if not self._players_modified:
            return list(self._config.player_priority), list(self._config.ignored_players)
        return self._read_players_list()

    def emit_refresh_players(self, _checked: bool = False) -> None:
        """Ask the application controller to re-scan running MPRIS players."""
        del _checked
        self._on_refresh_players()

    def remove_selected_player(self, _checked: bool = False) -> None:
        """Remove the selected offline player entry from the staged MPRIS list."""
        del _checked
        players_list = self._widgets.players_list
        row = players_list.currentRow()
        item = players_list.item(row) if row >= 0 else None
        if item is None:
            return
        player_id = item.data(_PLAYER_ID_ROLE)
        running = bool(item.data(_PLAYER_RUNNING_ROLE))
        if not isinstance(player_id, str) or not player_id or running:
            return
        self._populating_players = True
        try:
            players_list.takeItem(row)
            if players_list.count() == 0:
                self._add_empty_players_placeholder()
        finally:
            self._populating_players = False
        self._players_modified = True
        self._update_player_buttons()

    def emit_clear_cache(self, _checked: bool = False) -> None:
        """Submit the source page's clear-cache command to its owner."""
        del _checked
        self._on_clear_cache()

    def emit_manage_cache(self, _checked: bool = False) -> None:
        """Open the independent cache-management window through the owner."""
        del _checked
        self._on_manage_cache()

    def keep_one_source_checked(self, _item: QListWidgetItem | None = None) -> None:
        """Ensure the staged configuration always has one enabled source."""
        self._keep_one_source_checked(self._widgets.sources_list)

    def selected_sources(self) -> list[str]:
        """Return checked source identifiers in their current list order."""
        return self._selected_from(self._widgets.sources_list)

    def selected_display_sources(self) -> list[str]:
        """Return checked display source identifiers in their current list order."""
        return self._selected_from(self._widgets.display_sources_list)

    def keep_one_display_source_checked(self, _item: QListWidgetItem | None = None) -> None:
        """Ensure the staged configuration always has one display source."""
        self._keep_one_source_checked(self._widgets.display_sources_list)

    def _populate_players_list(
        self,
        priority: Sequence[str],
        ignored: Sequence[str],
        players: Sequence[PlayerInfo],
    ) -> None:
        """Render prioritized, newly detected, and ignored MPRIS players in order."""
        players_list = self._widgets.players_list
        by_id: dict[str, PlayerInfo] = {}
        discovered_order: list[str] = []
        for player in players:
            player_id = player.player_id
            if not player_id or player_id in by_id:
                continue
            by_id[player_id] = player
            discovered_order.append(player_id)

        entries: list[tuple[str, bool]] = []
        seen: set[str] = set()
        ignored_set = frozenset(ignored)
        for player_id in priority:
            if player_id and player_id not in seen:
                entries.append((player_id, True))
                seen.add(player_id)
        for player_id in discovered_order:
            if player_id not in seen and player_id not in ignored_set:
                entries.append((player_id, True))
                seen.add(player_id)
        for player_id in ignored:
            if player_id and player_id not in seen:
                entries.append((player_id, False))
                seen.add(player_id)

        self._populating_players = True
        try:
            players_list.clear()
            if not entries:
                self._add_empty_players_placeholder()
            else:
                for player_id, enabled in entries:
                    info = by_id.get(player_id)
                    running = info is not None and info.running
                    row_text = self._format_player_row(player_id, info)
                    item = QListWidgetItem(row_text)
                    item.setToolTip(row_text)
                    item.setData(_PLAYER_ID_ROLE, player_id)
                    item.setData(_PLAYER_RUNNING_ROLE, running)
                    item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                    item.setCheckState(Qt.CheckState.Checked if enabled else Qt.CheckState.Unchecked)
                    players_list.addItem(item)
        finally:
            self._populating_players = False
        self._update_player_buttons()

    def _add_empty_players_placeholder(self) -> None:
        item = QListWidgetItem(self._translator.text("player.none_detected"))
        item.setData(_PLAYER_ID_ROLE, None)
        item.setData(_PLAYER_RUNNING_ROLE, False)
        item.setFlags(Qt.ItemFlag.NoItemFlags)
        self._widgets.players_list.addItem(item)

    def _format_player_row(self, player_id: str, info: PlayerInfo | None) -> str:
        """Format one player row so identically named browser bridges stay distinct."""
        t = self._translator.text
        identity = info.identity.strip() if info is not None and info.identity else ""
        if identity and identity.casefold() != player_id.casefold():
            label = f"{identity} ({player_id})"
        else:
            label = identity or player_id

        if info is None or not info.running:
            return label + t("player.offline")

        status_key = _PLAYER_STATUS_KEYS.get((info.playback_status or "").lower(), "player.status.unknown")
        parts = [label, t(status_key)]
        if info.title:
            track = info.title
            if info.artist:
                track += t("player.track_artist").format(artist=info.artist)
            parts.append(track)
        if info.automatic:
            parts.insert(0, t("player.automatic"))
        return " · ".join(parts)

    def _read_players_list(self) -> tuple[list[str], list[str]]:
        """Read ``(checked_in_order, unchecked_in_order)`` from the MPRIS players list."""
        priority: list[str] = []
        ignored: list[str] = []
        players_list = self._widgets.players_list
        for i in range(players_list.count()):
            item = players_list.item(i)
            if item is None:
                continue
            player_id = item.data(_PLAYER_ID_ROLE)
            if not isinstance(player_id, str) or not player_id:
                continue
            if item.checkState() == Qt.CheckState.Checked:
                if player_id not in priority:
                    priority.append(player_id)
            else:
                if player_id not in ignored:
                    ignored.append(player_id)
        return priority, ignored

    def _mark_players_modified(self, *_args: object) -> None:
        """Record user edits to the MPRIS list once initial population completes."""
        if not self._populating_players:
            self._players_modified = True

    def _update_player_buttons(self, _row: int = -1) -> None:
        """Allow removing only offline remembered rows; running players are toggled instead."""
        players_list = self._widgets.players_list
        current = players_list.currentItem()
        removable = False
        if current is not None:
            player_id = current.data(_PLAYER_ID_ROLE)
            running = bool(current.data(_PLAYER_RUNNING_ROLE))
            removable = isinstance(player_id, str) and bool(player_id) and not running
        self._widgets.remove_player.setEnabled(removable)

    @staticmethod
    def _button_row(*buttons: QPushButton) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        for button in buttons:
            row.addWidget(button)
        row.addStretch(1)
        return row

    @staticmethod
    def _selected_from(source_list: QListWidget) -> list[str]:
        """Read checked identifiers from one ordered source list."""
        sources: list[str] = []
        for i in range(source_list.count()):
            item = source_list.item(i)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                sources.append(str(item.data(Qt.ItemDataRole.UserRole)))
        return sources

    @staticmethod
    def _keep_one_source_checked(source_list: QListWidget) -> None:
        """Check the first row when a source list would otherwise be empty."""
        rows = [source_list.item(i) for i in range(source_list.count())]
        if any(row is not None and row.checkState() == Qt.CheckState.Checked for row in rows):
            return
        first = next((row for row in rows if row is not None), None)
        if first is None:
            return
        blocked = source_list.signalsBlocked()
        source_list.blockSignals(True)
        try:
            first.setCheckState(Qt.CheckState.Checked)
        finally:
            source_list.blockSignals(blocked)

    def _hint(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("hint")
        label.setWordWrap(True)
        return label


__all__ = ["SettingsSourcesPageBuilder"]

"""Decide which MPRIS player the overlay follows.

Policy and its state only: no D-Bus, no Qt, no I/O. The provider reads the bus and
hands the readings here, so the rule that picks a player can be exercised without a
session bus — which is what the rule most needs, since every desktop presents a
different set of players and the interesting cases are the awkward combinations.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from ..playback.models import MprisPlayerPort
from ..players import normalize_player_id, normalize_player_policy
from .mpris_track import TrackInfo

#: How much later a rival must have started before the overlay follows it instead.
#: Two services that wrap the same playback announce themselves moments apart, and
#: without a margin the overlay would flip between them.
RECENT_PLAYER_MARGIN = 1.0

_FOLLOWABLE = frozenset({"Playing", "Paused"})
_PLASMA_BROWSER_BRIDGE = "plasma-browser-integration"
# Browser-native MPRIS services that KDE's plasma-browser-integration wraps. When
# both advertise playback (e.g. sites using MediaSession metadata), the bridge
# reports more accurate track metadata and seek positions than the raw browser bus.
_NATIVE_BROWSER_MPRIS_IDS = frozenset(
    {
        "chrome",
        "chromium",
        "firefox",
        "brave",
        "vivaldi",
        "edge",
        "opera",
        "zen",
        "librewolf",
        "floorp",
        "waterfox",
    }
)


@dataclass(frozen=True)
class PlayerRecord:
    """One player as it was found on the bus.

    Named rather than a tuple: the bus name and the playback status are both strings
    sitting next to each other, and a positional reading of the pair is a bug that
    type checking cannot see.
    """

    player: MprisPlayerPort | None
    bus_name: str
    status: str
    info: TrackInfo

    @property
    def has_track(self) -> bool:
        return bool(self.info.title or self.info.artist)

    @property
    def player_id(self) -> str:
        """Return the normalized MPRIS player identifier for policy matching."""
        return normalize_player_id(self.bus_name) or self.bus_name


class PlayerSelector:
    """Which player to follow, and the little history that decision needs."""

    def __init__(self) -> None:
        self.current_name: str | None = None
        #: Ordered normalized player IDs preferred when multiple players are active.
        self.priority: tuple[str, ...] = ()
        #: Normalized player IDs explicitly excluded from automatic selection.
        self.ignored: frozenset[str] = frozenset()
        #: When each player was first seen playing, used for the recency margin.
        self.playing_since: dict[str, float] = {}

    def set_policy(self, priority: Sequence[str], ignored: Sequence[str]) -> bool:
        """Replace priority order and ignore set; return whether the policy changed."""
        next_priority, cleaned_ignored = normalize_player_policy(priority, ignored)
        next_ignored = frozenset(cleaned_ignored)
        if next_priority == self.priority and next_ignored == self.ignored:
            return False
        self.priority = next_priority
        self.ignored = next_ignored
        for name in tuple(self.playing_since):
            if self.is_ignored(name):
                del self.playing_since[name]
        return True

    def is_ignored(self, bus_name: str) -> bool:
        """Return whether ``bus_name`` belongs to a user-ignored player."""
        return normalize_player_id(bus_name) in self.ignored

    def priority_rank(self, bus_name: str) -> int | None:
        """Return the configured zero-based priority rank for ``bus_name``, or ``None``."""
        player_id = normalize_player_id(bus_name)
        try:
            return self.priority.index(player_id)
        except ValueError:
            return None

    def reset(self) -> None:
        """Forget player selection history while retaining the configured policy."""
        self.current_name = None
        self.playing_since.clear()

    def forget_absent(self, present: set[str]) -> None:
        """Drop the history of players that are no longer on the bus."""
        for name in tuple(self.playing_since):
            if name not in present:
                del self.playing_since[name]

    def observe(self, bus_name: str, status: str, at: float) -> None:
        """Record whether a player is playing, and since when."""
        if status == "Playing":
            self.playing_since.setdefault(bus_name, at)
        else:
            self.playing_since.pop(bus_name, None)

    def order_to_poll(self, names: list[str]) -> list[str]:
        """The bus names to read, current player first so a tie keeps the current one."""
        ordered = list(names)
        if self.current_name in ordered:
            ordered.remove(self.current_name)
            ordered.insert(0, self.current_name)
        return ordered

    def score(self, record: PlayerRecord, *, bridge_present: bool = False) -> tuple[int, int, int, int, int, int, int]:
        """Rank a Playing candidate: user priority, metadata, bridge preference, recency, continuity.

        A source that names no performer cannot win on recency over one that does.
        When ``plasma-browser-integration`` is playing alongside a native browser
        MPRIS service (Chrome/Firefox), the bridge also takes precedence by default
        even when both advertise MediaSession artist metadata. Explicit user priority
        overrides these defaults.
        """
        return self._rank_key(record, bridge_present=bridge_present, use_recency=True)

    def _rank_key(
        self,
        record: PlayerRecord,
        *,
        bridge_present: bool,
        use_recency: bool,
    ) -> tuple[int, int, int, int, int, int, int]:
        """Compute one comparable rank tuple for active or fallback candidates."""
        rank = self.priority_rank(record.bus_name)
        prefer_over_native_browser = 0 if (bridge_present and record.player_id in _NATIVE_BROWSER_MPRIS_IDS) else 1
        started_more_recently = 0
        if use_recency:
            current_started = self.playing_since.get(self.current_name or "")
            candidate_started = self.playing_since.get(record.bus_name)
            started_more_recently = int(
                current_started is not None
                and candidate_started is not None
                and candidate_started - current_started > RECENT_PLAYER_MARGIN
            )
        return (
            1 if rank is not None else 0,
            -rank if rank is not None else 0,
            1 if record.info.artist else 0,
            prefer_over_native_browser,
            started_more_recently,
            1 if record.info.title else 0,
            1 if record.bus_name == self.current_name else 0,
        )

    def _pick_best(self, candidates: list[PlayerRecord], *, use_recency: bool) -> PlayerRecord:
        bridge_present = any(record.player_id == _PLASMA_BROWSER_BRIDGE for record in candidates)
        return max(
            candidates,
            key=lambda record: self._rank_key(record, bridge_present=bridge_present, use_recency=use_recency),
        )

    def choose(self, records: list[PlayerRecord]) -> PlayerRecord | None:
        """Pick the player to follow, or None when nothing qualifies.

        One policy for both the poll and the settings picker. Ignored players are
        excluded up front. Among Playing players with track metadata, user-configured
        priority wins first; pausing a higher-priority player still allows another
        actively Playing player to take over.
        """
        eligible = [
            record
            for record in records
            if record.status in _FOLLOWABLE and not self.is_ignored(record.bus_name)
        ]
        playing = [r for r in eligible if r.status == "Playing" and r.has_track]
        if playing:
            return self._pick_best(playing, use_recency=True)
        current = next((r for r in eligible if r.bus_name == self.current_name), None)
        if current is not None and current.status == "Paused" and current.has_track:
            return current
        paused = [r for r in eligible if r.status == "Paused" and r.has_track]
        if paused:
            return self._pick_best(paused, use_recency=False)
        playing_empty = [r for r in eligible if r.status == "Playing"]
        if playing_empty:
            return self._pick_best(playing_empty, use_recency=False)
        return None

    def automatic_name(self, records: list[PlayerRecord]) -> str | None:
        chosen = self.choose(records)
        return chosen.bus_name if chosen is not None else None

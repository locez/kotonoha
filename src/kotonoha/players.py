"""What the UI needs to know about a media player, without knowing the transport.

The settings window lists the players it can lock onto. Describing a row needs
none of D-Bus, so this type lives apart from the provider that discovers them
and apart from the lyrics model, which is about lyric payloads rather than
players.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass

_MPRIS_BUS_PREFIX = "org.mpris.MediaPlayer2."
_INSTANCE_SUFFIX = re.compile(r"\.instance[^.]*$")


def normalize_player_id(name: str) -> str:
    """Return a stable MPRIS player ID without bus prefix or ephemeral instance suffix.

    Examples:
        ``org.mpris.MediaPlayer2.chromium.instance12345`` -> ``chromium``
        ``org.mpris.MediaPlayer2.firefox.instance_1_298`` -> ``firefox``
        ``org.mpris.MediaPlayer2.plasma-browser-integration`` -> ``plasma-browser-integration``
        ``org.mpris.MediaPlayer2.com.github.neithern.g4music`` -> ``com.github.neithern.g4music``
    """
    cleaned = name.strip()
    if not cleaned:
        return ""
    if cleaned.startswith(_MPRIS_BUS_PREFIX):
        cleaned = cleaned[len(_MPRIS_BUS_PREFIX) :]
    cleaned = _INSTANCE_SUFFIX.sub("", cleaned)
    return cleaned.strip()


def normalize_player_ids(names: object) -> tuple[str, ...]:
    """Normalize an iterable of MPRIS player names, de-duplicated in order."""
    if isinstance(names, (str, bytes)) or not isinstance(names, Iterable):
        return ()
    cleaned: list[str] = []
    seen: set[str] = set()
    for entry in names:
        if not isinstance(entry, str):
            continue
        normalized = normalize_player_id(entry)
        if normalized and normalized not in seen:
            cleaned.append(normalized)
            seen.add(normalized)
    return tuple(cleaned)


def normalize_player_policy(priority: object, ignored: object) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """Normalize prioritized and ignored MPRIS player lists while keeping them disjoint."""
    cleaned_ignored = normalize_player_ids(ignored)
    ignored_set = frozenset(cleaned_ignored)
    cleaned_priority = tuple(pid for pid in normalize_player_ids(priority) if pid not in ignored_set)
    return cleaned_priority, cleaned_ignored


@dataclass(frozen=True)
class PlayerInfo:
    """One media player, as a row in the picker."""

    bus_name: str
    identity: str
    # What the row shows besides the name, so two browsers can be told apart.
    title: str = ""
    artist: str = ""
    playback_status: str = ""
    automatic: bool = False
    running: bool = True

    @property
    def player_id(self) -> str:
        """Return the stable MPRIS player identifier shared across restarts."""
        return normalize_player_id(self.bus_name) or self.bus_name


__all__ = ["PlayerInfo", "normalize_player_id", "normalize_player_ids", "normalize_player_policy"]

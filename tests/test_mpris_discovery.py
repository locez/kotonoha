"""Finding players on the bus, and choosing between them.

Which player the overlay follows is decided from readings the session hands over,
so these describe the discovery and the picker; the policy itself has its own
tests, and what happens to a track once a player is chosen has another file.
"""


from kotonoha.providers.mpris_adapter import MprisPlaybackAdapter
from kotonoha.providers.mpris_playback import MprisPlaybackCoordinator
from kotonoha.providers.mpris_session import MprisSession
from kotonoha.providers.mpris_track import TrackInfo
from kotonoha.providers.player_selection import RECENT_PLAYER_MARGIN


class _Variant:
    """What dbus hands back for a single property read: a Variant, not an a{sv} map."""

    def __init__(self, value):
        self.value = value

class _FakeSession:
    """A session bus with the players a test declares, and nothing else.

    The reads are an object the provider is given rather than module functions to
    patch, so a test states which players exist instead of intercepting D-Bus.
    """

    def __init__(self, players):
        #: {bus_name: (player_obj, status, TrackInfo)}
        self._players = players
        self.connected = True
        self.subscribed_to = None

    async def connect(self):
        self.connected = True

    async def player_names(self):
        return sorted(self._players)

    async def player(self, name):
        found = self._players.get(name)
        return None if found is None else found[0]

    async def status(self, player):
        return next(status for _p, status, _i in self._players.values() if _p is player)

    async def track(self, player):
        return next(info for _p, _s, info in self._players.values() if _p is player)

    async def position(self, _player):
        return None

    async def identity(self):
        return ""

    async def describe(self, name):
        _player, status, info = self._players[name]
        return "", status, info

    async def subscribe(self, name, _on_change):
        self.subscribed_to = name

    def close(self):
        self.connected = False


def _coordinator(players, *, priority=(), ignored=()):
    """players: {bus_name: (player_obj, status, TrackInfo)}."""
    coordinator = MprisPlaybackCoordinator(
        session=_FakeSession(players),
        playback_adapter=MprisPlaybackAdapter(),
    )
    coordinator.set_player_policy(priority, ignored)
    return coordinator


async def test_coordinator_prefers_complete_metadata_over_alphabetical():
    # Chrome sorts first but reports an empty artist; PBI has the real artist.
    chromium = ("chrome", "Playing", TrackInfo("Song - YouTube", "", "", 180.0, "/c"))
    pbi = ("pbi", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/p"))
    players = {
        "org.mpris.MediaPlayer2.chromium.instance1": chromium,
        "org.mpris.MediaPlayer2.plasma-browser-integration": pbi,
    }
    coordinator = _coordinator(players)

    await coordinator.poll_once(now=0.0)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.plasma-browser-integration"


async def test_coordinator_prefers_plasma_bridge_over_native_browser_when_both_have_artist():
    chromium = ("chrome", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/c"))
    pbi = ("pbi", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/p"))
    players = {
        "org.mpris.MediaPlayer2.chromium.instance1": chromium,
        "org.mpris.MediaPlayer2.plasma-browser-integration": pbi,
    }
    coordinator = _coordinator(players)

    await coordinator.poll_once(now=0.0)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.plasma-browser-integration"


async def test_coordinator_prefers_player_that_started_recently():
    old = ("old", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/old"))
    new = ("new", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/new"))
    players = {"org.mpris.MediaPlayer2.old": old}
    coordinator = _coordinator(players)

    await coordinator.poll_once(now=0.0)
    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.old"

    players["org.mpris.MediaPlayer2.new"] = new
    await coordinator.poll_once(now=20.0)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.new"


async def test_coordinator_keeps_current_when_new_player_is_within_recency_margin():
    old = ("old", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/old"))
    new = ("new", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/new"))
    players = {"org.mpris.MediaPlayer2.old": old}
    coordinator = _coordinator(players)

    await coordinator.poll_once(now=0.0)
    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.old"

    players["org.mpris.MediaPlayer2.new"] = new
    await coordinator.poll_once(now=RECENT_PLAYER_MARGIN / 2)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.old"


async def test_coordinator_priority_beats_recently_started_rival():
    preferred = ("preferred", "Playing", TrackInfo("Song", "", "", 180.0, "/preferred"))
    rival = ("rival", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/rival"))
    players = {"org.mpris.MediaPlayer2.preferred.instance12": preferred}
    coordinator = _coordinator(players, priority=["preferred"])

    await coordinator.poll_once(now=0.0)
    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.preferred.instance12"

    players["org.mpris.MediaPlayer2.rival"] = rival
    await coordinator.poll_once(now=20.0)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.preferred.instance12"


async def test_coordinator_clears_selection_when_player_vanishes():
    vanished = ("vanished", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/vanished"))
    players = {"org.mpris.MediaPlayer2.vanished": vanished}
    coordinator = _coordinator(players)

    await coordinator.poll_once(now=0.0)
    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.vanished"

    players.clear()
    await coordinator.poll_once(now=20.0)
    assert coordinator.current_player_name is None


async def test_coordinator_ignored_player_is_skipped_even_when_playing_alone():
    ignored_player = ("ignored", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/ignored"))
    players = {"org.mpris.MediaPlayer2.chromium.instance1": ignored_player}
    coordinator = _coordinator(players, ignored=["chromium"])

    await coordinator.poll_once(now=0.0)

    assert coordinator.current_player_name is None


async def test_coordinator_absent_priority_falls_back_to_automatic():
    rival = ("rival", "Playing", TrackInfo("Song", "Artist", "Album", 180.0, "/rival"))
    players = {"org.mpris.MediaPlayer2.rival": rival}
    coordinator = _coordinator(players, priority=["closed"])

    await coordinator.poll_once(now=0.0)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.rival"


async def test_coordinator_falls_back_to_only_source():
    only = ("chrome", "Playing", TrackInfo("Song - YouTube", "", "", 180.0, "/c"))
    players = {"org.mpris.MediaPlayer2.chromium.instance1": only}
    coordinator = _coordinator(players)

    await coordinator.poll_once(now=0.0)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.chromium.instance1"


class _PlayerProperties:
    def __init__(self, identity, status, metadata):
        self.identity = _Variant(identity)
        self.status = _Variant(status)
        self.metadata = _Variant(metadata)

    async def call_get(self, _interface, _property):
        return self.identity

    async def call_get_all(self, _interface):
        return {
            "PlaybackStatus": self.status,
            "Metadata": self.metadata,
        }


class _PlayerObject:
    def __init__(self, properties, interfaces: frozenset[str]):
        self.properties = properties
        self._interfaces = interfaces

    def get_interface(self, interface):
        from dbus_fast.errors import InterfaceNotFoundError

        if interface not in self._interfaces:
            raise InterfaceNotFoundError(f"interface not found on this object: {interface}")
        if interface == "org.freedesktop.DBus.Properties":
            return self.properties
        raise AssertionError(interface)


class _DiscoveryBus:
    """A session bus holding exactly the players a test declares."""

    def __init__(self, players):
        self.players = players

    async def introspect(self, _name, _path):
        return object()

    def get_proxy_object(self, name, _path, introspection):
        if name == "org.freedesktop.DBus":
            return _NameDirectory(self.players)
        from dbus_fast.introspection import Node

        interfaces = frozenset(iface.name for iface in Node.parse(introspection).interfaces)
        return _PlayerObject(self.players[name], interfaces)


class _NameDirectory:
    """The bus's own object, which answers who is on it."""

    def __init__(self, players):
        self._players = players

    def get_interface(self, _name):
        return self

    async def call_list_names(self):
        return [*self._players, "org.freedesktop.Notifications"]


async def test_coordinator_available_players_reports_track_status_and_automatic_choice():
    playing_metadata = {
        "xesam:title": "Song",
        "xesam:artist": ["Artist"],
        "mpris:trackid": "/playing",
    }
    idle_metadata = {"mpris:trackid": "/idle"}
    players = {
        "org.mpris.MediaPlayer2.firefox.instance_1_298": _PlayerProperties(
            "Mozilla firefox", "Playing", playing_metadata
        ),
        "org.mpris.MediaPlayer2.plasma-browser-integration": _PlayerProperties(
            "Mozilla Firefox", "Stopped", idle_metadata
        ),
    }
    coordinator = MprisPlaybackCoordinator(
        session=MprisSession(bus=_DiscoveryBus(players)),
        playback_adapter=MprisPlaybackAdapter(),
    )

    result = await coordinator.available_players()

    assert result[0].title == "Song"
    assert result[0].artist == "Artist"
    assert result[0].playback_status == "Playing"
    assert result[0].automatic is True
    assert result[1].title == ""
    assert result[1].playback_status == "Stopped"
    assert result[1].automatic is False
async def test_coordinator_picker_marks_the_player_the_poll_would_follow():
    # The picker carried its own copy of the selection policy which ordered the last
    # two fallbacks the other way round: a Playing player reporting no metadata beat
    # a Paused one that reports a track, while the poll chose the opposite.
    players = {
        "org.mpris.MediaPlayer2.a-playing-empty": _PlayerProperties("Empty", "Playing", {}),
        "org.mpris.MediaPlayer2.b-paused-song": _PlayerProperties(
            "Paused", "Paused", {"xesam:title": "Song", "xesam:artist": ["Artist"]}
        ),
    }

    coordinator = MprisPlaybackCoordinator(
        session=MprisSession(bus=_DiscoveryBus(players)),
        playback_adapter=MprisPlaybackAdapter(),
    )

    result = await coordinator.available_players()

    marked = [p.bus_name for p in result if p.automatic]
    assert marked == ["org.mpris.MediaPlayer2.b-paused-song"], (
        "the picker marked a player the poll would not follow"
    )


async def test_coordinator_source_with_no_artist_never_wins_on_recency():
    # Measured with both browsers open at once: Chrome and Firefox each publish their
    # own MPRIS service beside the Plasma Browser Integration bridge. The native ones
    # carry the raw tab title, an empty artist and no usable url, and they announce
    # themselves after the bridge, so recency handed the overlay a source that cannot
    # match anything — 'Ed Sheeran - Shape of You' with no artist while the bridge
    # was reporting 薛之谦 / 动物世界.
    bridge = ("bridge", "Playing", TrackInfo("动物世界", "薛之谦", "渡 The Crossing", 230.0, "/b"))
    native = ("native", "Playing", TrackInfo("(86) 动物世界 - YouTube Music", "", "", 230.0, "/n"))
    players = {"org.mpris.MediaPlayer2.plasma-browser-integration": bridge}
    coordinator = _coordinator(players)

    await coordinator.poll_once(now=0.0)
    players["org.mpris.MediaPlayer2.chromium.instance1"] = native
    await coordinator.poll_once(now=20.0)

    assert coordinator.current_player_name == "org.mpris.MediaPlayer2.plasma-browser-integration"


async def test_coordinator_available_players_deduplicates_instances_and_remembers_closed_players():
    bus = _DiscoveryBus(
        {
            "org.mpris.MediaPlayer2.mpv.instance1": _PlayerProperties("mpv", "Stopped", {}),
            "org.mpris.MediaPlayer2.mpv.instance2": _PlayerProperties(
                "mpv",
                "Playing",
                {"xesam:title": "Track", "xesam:artist": ["Band"]},
            ),
            "org.mpris.MediaPlayer2.chromium.instance5": _PlayerProperties(
                "Chromium",
                "Playing",
                {"xesam:title": "Web", "xesam:artist": ["Band"]},
            ),
        }
    )
    coordinator = MprisPlaybackCoordinator(
        session=MprisSession(bus=bus),
        playback_adapter=MprisPlaybackAdapter(),
    )
    coordinator.set_player_policy(["mpv"], ["chromium"])

    first = await coordinator.available_players()
    first_by_id = {p.player_id: p for p in first}
    assert list(first_by_id) == ["chromium", "mpv"]
    assert first_by_id["mpv"].playback_status == "Playing"
    assert first_by_id["mpv"].automatic is True
    assert first_by_id["chromium"].automatic is False

    # Close mpv: it remains visible as a session-remembered offline player so the user
    # can still reorder or configure it in Settings without reopening mpv.
    del bus.players["org.mpris.MediaPlayer2.mpv.instance1"]
    del bus.players["org.mpris.MediaPlayer2.mpv.instance2"]
    second = await coordinator.available_players()
    by_id = {p.player_id: p for p in second}
    assert set(by_id) == {"chromium", "mpv"}
    assert by_id["mpv"].running is False
    assert by_id["mpv"].identity == "mpv"
    assert by_id["chromium"].running is True
    assert by_id["chromium"].automatic is False


def test_mpris_introspection_declares_properties_and_player_interfaces():
    # dbus-fast resolves get_interface() strictly against the XML passed to
    # get_proxy_object(). Omitting org.freedesktop.DBus.Properties broke
    # describe(), identity(), and PropertiesChanged subscriptions on real buses
    # while mock buses that bypassed XML parsing stayed green.
    from dbus_fast.introspection import Node

    from kotonoha.providers.mpris_session import MPRIS_INTROSPECTION, PLAYER_IFACE, PROPERTIES_IFACE

    node = Node.parse(MPRIS_INTROSPECTION)
    interfaces = {iface.name: iface for iface in node.interfaces}

    assert PROPERTIES_IFACE in interfaces
    props = interfaces[PROPERTIES_IFACE]
    assert {m.name for m in props.methods} >= {"Get", "GetAll"}
    assert {s.name for s in props.signals} >= {"PropertiesChanged"}

    assert PLAYER_IFACE in interfaces
    player = interfaces[PLAYER_IFACE]
    assert {p.name for p in player.properties} >= {"Metadata", "PlaybackStatus", "Position"}

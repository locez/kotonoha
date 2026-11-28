"""The rule that picks a player, exercised without a session bus.

Every desktop presents a different set of players, and the cases that matter are
the awkward combinations — two services wrapping one playback, a locked player that
went quiet, a source with no performer. None of them need D-Bus to describe.
"""

from kotonoha.players import normalize_player_id
from kotonoha.providers.mpris_track import TrackInfo
from kotonoha.providers.player_selection import RECENT_PLAYER_MARGIN, PlayerRecord, PlayerSelector


def _record(name, status="Playing", title="Song", artist="Artist"):
    return PlayerRecord(None, name, status, TrackInfo(title, artist, "", 180.0, f"/{name}"))


def test_normalize_player_id_strips_prefix_and_ephemeral_instance_suffix():
    assert normalize_player_id("org.mpris.MediaPlayer2.chromium.instance12345") == "chromium"
    assert normalize_player_id("org.mpris.MediaPlayer2.firefox.instance_1_298") == "firefox"
    assert normalize_player_id("org.mpris.MediaPlayer2.mpv.instance9876") == "mpv"
    assert (
        normalize_player_id("org.mpris.MediaPlayer2.plasma-browser-integration")
        == "plasma-browser-integration"
    )
    assert (
        normalize_player_id("org.mpris.MediaPlayer2.com.github.neithern.g4music")
        == "com.github.neithern.g4music"
    )
    assert (
        normalize_player_id("org.mpris.MediaPlayer2.com.github.neithern.g4music.instance42")
        == "com.github.neithern.g4music"
    )
    assert normalize_player_id("  vlc  ") == "vlc"
    assert normalize_player_id("org.mpris.MediaPlayer2.") == ""
    assert normalize_player_id("   ") == ""


def test_a_source_with_no_performer_never_wins_on_recency():
    # Chrome and Firefox each publish their own service beside the Plasma bridge that
    # wraps the same playback, carrying the raw tab title and an empty artist, and
    # they announce themselves after it.
    selector = PlayerSelector()
    bridge = _record("bridge", title="动物世界", artist="薛之谦")
    native = _record("native", title="(86) 动物世界 - YouTube Music", artist="")
    selector.current_name = "bridge"
    selector.observe("bridge", "Playing", 0.0)
    selector.observe("native", "Playing", 20.0)

    assert selector.choose([bridge, native]) is bridge


def test_plasma_browser_bridge_beats_native_browser_even_when_both_have_artist():
    # Sites implementing MediaSession (such as singspree.com) populate artist on both
    # Chrome/Firefox native MPRIS and plasma-browser-integration. Chrome sorts before
    # plasma-browser-integration alphabetically and can announce itself later; the
    # bridge must still win by default.
    selector = PlayerSelector()
    chrome = _record("org.mpris.MediaPlayer2.chrome.instance123", title="Song", artist="Artist")
    bridge = _record("org.mpris.MediaPlayer2.plasma-browser-integration", title="Song", artist="Artist")
    selector.observe(bridge.bus_name, "Playing", 0.0)
    selector.observe(chrome.bus_name, "Playing", 20.0)

    assert selector.choose([chrome, bridge]) is bridge


def test_a_newer_player_wins_when_both_name_a_performer():
    # What the recency rule was added for: the listener started something else.
    selector = PlayerSelector()
    old, new = _record("old"), _record("new")
    selector.current_name = "old"
    selector.observe("old", "Playing", 0.0)
    selector.observe("new", "Playing", RECENT_PLAYER_MARGIN * 2)

    assert selector.choose([old, new]) is new


def test_a_rival_inside_the_margin_does_not_steal_the_overlay():
    selector = PlayerSelector()
    old, new = _record("old"), _record("new")
    selector.current_name = "old"
    selector.observe("old", "Playing", 0.0)
    selector.observe("new", "Playing", RECENT_PLAYER_MARGIN / 2)

    assert selector.choose([old, new]) is old


def test_user_priority_orders_active_players_across_instance_pids():
    selector = PlayerSelector()
    selector.set_policy(["mpv", "vlc", "plasma-browser-integration"], [])
    mpv = _record("org.mpris.MediaPlayer2.mpv.instance4321", artist="")
    vlc = _record("org.mpris.MediaPlayer2.vlc.instance9876")
    bridge = _record("org.mpris.MediaPlayer2.plasma-browser-integration")
    spotify = _record("org.mpris.MediaPlayer2.spotify")
    selector.observe(mpv.bus_name, "Playing", 0.0)
    selector.observe(spotify.bus_name, "Playing", 30.0)

    assert selector.choose([spotify, bridge, vlc, mpv]) is mpv
    assert selector.choose([spotify, bridge, vlc]) is vlc
    assert selector.choose([spotify, bridge]) is bridge


def test_pausing_a_higher_priority_player_lets_another_playing_player_take_over():
    selector = PlayerSelector()
    selector.set_policy(["mpv", "plasma-browser-integration"], [])
    mpv_paused = _record("org.mpris.MediaPlayer2.mpv.instance4321", status="Paused")
    bridge_playing = _record("org.mpris.MediaPlayer2.plasma-browser-integration", status="Playing")

    assert selector.choose([mpv_paused, bridge_playing]) is bridge_playing


def test_ignored_players_are_excluded_even_when_playing_alone():
    selector = PlayerSelector()
    selector.set_policy([], ["chromium"])
    chromium = _record("org.mpris.MediaPlayer2.chromium.instance123")
    bridge = _record("org.mpris.MediaPlayer2.plasma-browser-integration")

    assert selector.choose([chromium]) is None
    assert selector.choose([chromium, bridge]) is bridge


def test_explicit_priority_overrides_default_plasma_bridge_preference():
    selector = PlayerSelector()
    selector.set_policy(["chromium", "plasma-browser-integration"], [])
    chromium = _record("org.mpris.MediaPlayer2.chromium.instance123")
    bridge = _record("org.mpris.MediaPlayer2.plasma-browser-integration")

    assert selector.choose([bridge, chromium]) is chromium


def test_a_paused_player_with_a_track_beats_a_playing_one_without():
    # One policy for the poll and the settings picker. The picker used to order these
    # the other way round and marked a player as Current that the poll would not follow.
    selector = PlayerSelector()
    silent = _record("silent", status="Playing", title="", artist="")
    paused = _record("paused", status="Paused")

    assert selector.choose([silent, paused]) is paused


def test_nothing_playable_selects_nothing():
    assert PlayerSelector().choose([_record("stopped", status="Stopped")]) is None
    assert PlayerSelector().choose([]) is None


def test_a_vanished_player_loses_its_stamp():
    selector = PlayerSelector()
    selector.observe("gone", "Playing", 1.0)
    selector.observe("here", "Playing", 1.0)

    selector.forget_absent({"here"})

    assert "gone" not in selector.playing_since
    assert "here" in selector.playing_since


def test_the_current_player_is_polled_first():
    # A tie keeps the current source, which only holds if it is seen first.
    selector = PlayerSelector()
    selector.current_name = "b"

    assert selector.order_to_poll(["a", "b", "c"]) == ["b", "a", "c"]
    assert selector.order_to_poll(["a", "c"]) == ["a", "c"]

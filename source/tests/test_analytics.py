"""Usage counts (pick 1): fixed event names only, sent as Vercel page views, never any bill data."""

from sadabill import analytics, pwa


def test_queue_keeps_known_events_and_drops_anything_else():
    state = {}
    analytics.queue(state, "start")
    analytics.queue(state, analytics.read_event("LESCO"))
    analytics.queue(state, "read/Ali Khan")  # anything not on the list never leaves
    analytics.queue(state, "ask")
    assert state["sb_events"] == ["start", "read/lesco", "ask"]


def test_read_event_maps_providers():
    assert analytics.read_event("KE") == "read/ke"
    assert analytics.read_event(None) == "read/other"
    assert analytics.read_event("MEPCO") == "read/other"


def test_flush_sends_once_then_nothing():
    state = {}
    analytics.queue(state, "start")
    html = analytics.flush_html(state)
    assert '["start"]' in html and "sbEvent" in html
    assert analytics.flush_html(state) is None


def test_event_names_are_safe_paths():
    for name in analytics.EVENTS:
        assert analytics._NAME.match(name), name


def test_head_has_vercel_script_and_browser_steps():
    page = pwa.inject("<html><head></head><body></body></html>")
    assert "/_vercel/insights/script.js" in page
    for step in ("shared-in", "open-app", "installed", "share"):
        assert f"'{step}'" in page
    assert "/e/" in page

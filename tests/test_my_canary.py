from lab.canary import StickyRouter


def test_existing_session_keeps_cohort_when_percentage_changes():
    router = StickyRouter()
    router.set_percent(0)
    assert router.assign("ticket-1") == "stable"
    router.set_percent(100)
    assert router.assign("ticket-1") == "stable"
    assert router.assign("ticket-2") == "canary"


def test_abort_drains_existing_canary_and_routes_new_sessions_to_stable():
    router = StickyRouter()
    router.set_percent(100)
    assert router.assign("z-ticket") == "canary"
    assert router.assign("a-ticket") == "canary"
    assert router.abort() == ["a-ticket", "z-ticket"]
    assert router.canary_percent == 0
    assert router.assign("z-ticket") == "canary"
    assert router.assign("new-ticket") == "stable"

"""weekly picks: brand-new shows that start with 3 episodes and grow as people watch"""
from datetime import timedelta
from trials import state
from trials.jobs import Clients, daily_decide, follow_viewers, iso, like_threshold, weekly_add
from fakes import FakeJellyfin, FakeNtfy, FakeSeerr, FakeSonarr, NOW, ep, make_cfg


def world(tmp_path, **kw):
    cfg = make_cfg(tmp_path, **kw)
    c = Clients(FakeSonarr(), FakeJellyfin(), FakeSeerr(), FakeNtfy())
    st = state.empty()
    c.seerr.add_show(5, 1005, "New Show")
    c.sonarr.lookups[1005] = {"title": "New Show", "tvdbId": 1005}
    weekly_add(cfg, c, st, NOW)                  # E01-E04 aired, E05-E06 still to come
    rec = st["shows"]["1005"]
    return cfg, c, st, rec, rec["sonarr_id"]


def have(c, sid, *numbers):
    for e in c.sonarr.eps[sid]:
        if e["episodeNumber"] in numbers:
            e["hasFile"] = True


def voting_over(c, rec, sid):
    have(c, sid, 1, 2, 3, 4)
    rec["window_start"] = iso(NOW - timedelta(days=22))
    c.jellyfin.index[rec["path"]] = {"Id": "jf1"}


def test_window_opens_once_the_first_episodes_are_in_and_indexed(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    have(c, sid, 1, 2)
    c.sonarr.calls.clear()
    daily_decide(cfg, c, st, NOW)
    assert rec["window_start"] is None and ("search", (sid * 100 + 3,)) in c.sonarr.calls
    have(c, sid, 3)                               # E04 is out too, but isn't wanted yet
    daily_decide(cfg, c, st, NOW)
    assert rec["window_start"] is None            # not indexed yet
    c.jellyfin.index[rec["path"]] = {"Id": "jf1"}
    lines = daily_decide(cfg, c, st, NOW)
    assert rec["window_start"] == iso(NOW) and "voting open for 21 days" in lines[0]


def test_slow_season_opens_after_arrival_days_with_what_arrived(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    have(c, sid, 1)
    c.jellyfin.index[rec["path"]] = {"Id": "jf1"}
    lines = daily_decide(cfg, c, st, NOW + timedelta(days=15))
    assert rec["window_start"] == iso(NOW + timedelta(days=15)) and "1/3 episodes arrived" in lines[0]


def test_nothing_arrived_after_arrival_days_is_dropped(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    lines = daily_decide(cfg, c, st, NOW + timedelta(days=15))
    assert ("delete", sid, False) in c.sonarr.calls and rec["status"] == "unavailable"
    assert any("never arrived" in l for l in lines)


def test_finished_threshold_is_three_or_everything_available():
    assert [like_threshold(3, n) for n in (0, 1, 2, 3, 10)] == [1, 1, 2, 3, 3]


def test_verdict_counts_any_season_1_episode(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    voting_over(c, rec, sid)
    eps = lambda *played: [ep(f"e{i}", i, played=i in played) for i in range(1, 5)]
    c.jellyfin.users_list.append({"Id": "u3", "Name": "carol"})
    c.jellyfin.eps[("jf1", "u1")] = eps(2, 3, 4)        # finished 3 (not E01-03): like
    c.jellyfin.eps[("jf1", "u2")] = eps(4)              # only finished 1: dislike
    c.jellyfin.eps[("jf1", "u3")] = eps()
    c.jellyfin.eps[("jf1", "u3")][3]["UserData"]["PlaybackPositionTicks"] = 5    # gave up in E04: dislike
    lines = daily_decide(cfg, c, st, NOW)
    assert any("REJECTED New Show (1 like / 2 dislike)" in l for l in lines)


def test_short_season_finished_counts_as_like(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    voting_over(c, rec, sid)
    c.jellyfin.eps[("jf1", "u1")] = [ep("e1", 1, True), ep("e2", 2, True)]     # all that's in Jellyfin
    lines = daily_decide(cfg, c, st, NOW)
    assert any("KEPT New Show (1 like / 0 dislike)" in l for l in lines)


def test_keep_follows_future_seasons(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    voting_over(c, rec, sid)
    c.jellyfin.eps[("jf1", "u1")] = [ep("e1", 1)]
    c.jellyfin.like[("jf1", "u1")] = True
    daily_decide(cfg, c, st, NOW)
    # monitor_all_and_search: every season monitored, monitorNewItems "all", searched (see test_clients)
    assert ("move", sid, "/data/media/tv") in c.sonarr.calls and ("monitor_all", sid) in c.sonarr.calls
    assert rec["status"] == "moving" and rec["played"]["u1"] == {"S01E01": {"played": False, "ticks": 0, "count": 0, "date": None}}


def test_drop_deletes_and_rejects(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    voting_over(c, rec, sid)
    c.jellyfin.eps[("jf1", "u1")] = [ep("e1", 1)]
    c.jellyfin.like[("jf1", "u1")] = False
    daily_decide(cfg, c, st, NOW)
    assert ("delete", sid, True) in c.sonarr.calls and st["rejected"] == [1005]


def test_no_episodes_in_jellyfin_postpones(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    voting_over(c, rec, sid)
    lines = daily_decide(cfg, c, st, NOW)
    assert rec["status"] == "active" and any("decision postponed" in l for l in lines)


def test_episodes_monitored_by_the_trial_are_not_a_user_extension(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    have(c, sid, 1, 2, 3, 4)
    rec["window_start"] = iso(NOW)
    daily_decide(cfg, c, st, NOW)
    assert rec["status"] == "active"
    c.sonarr.eps[sid].append({"id": 7777, "seasonNumber": 2, "episodeNumber": 1, "monitored": True, "hasFile": False})
    rec["known_episode_ids"].append(7777)        # a known S2 episode someone switched on
    daily_decide(cfg, c, st, NOW)
    assert rec["status"] == "moving"


def monitored(c, sid):
    return [e["episodeNumber"] for e in c.sonarr.eps[sid] if e["monitored"]]


def watching(c, rec, user, *started):
    c.jellyfin.index[rec["path"]] = {"Id": "jf1"}
    c.jellyfin.eps[("jf1", user)] = [ep(f"e{i}", i, ticks=5 if i in started else 0) for i in range(1, 7)]


def test_next_episodes_follow_the_furthest_viewer(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    assert monitored(c, sid) == [1, 2, 3]
    have(c, sid, 1, 2, 3)
    watching(c, rec, "u1", 1)
    assert follow_viewers(cfg, c, st, NOW) == [] and monitored(c, sid) == [1, 2, 3]   # two more are there already
    c.sonarr.calls.clear()
    watching(c, rec, "u2", 1, 2)
    follow_viewers(cfg, c, st, NOW)
    assert monitored(c, sid) == [1, 2, 3, 4] and ("search", (sid * 100 + 4,)) in c.sonarr.calls
    watching(c, rec, "u2", 3)
    follow_viewers(cfg, c, st, NOW)                 # E05 isn't out: monitored, so it comes when it airs
    assert monitored(c, sid) == [1, 2, 3, 4, 5] and c.sonarr.calls[-1] == ("search", ())
    n = len(c.sonarr.calls)
    assert follow_viewers(cfg, c, st, NOW) == [] and len(c.sonarr.calls) == n         # nothing new: nothing repeated


def test_a_wanted_episode_listed_later_is_picked_up(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    late = [c.sonarr.eps[sid].pop() for _ in range(3)]   # Sonarr only knows E01-E03
    watching(c, rec, "u1", 3)
    follow_viewers(cfg, c, st, NOW)
    c.sonarr.eps[sid] += late
    follow_viewers(cfg, c, st, NOW)
    assert sorted(monitored(c, sid)) == [1, 2, 3, 4, 5]


def test_low_space_waits_and_tries_again(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    watching(c, rec, "u1", 2)
    c.sonarr.free = 1e11
    follow_viewers(cfg, c, st, NOW)
    assert monitored(c, sid) == [1, 2, 3]
    c.sonarr.free = 5e12
    follow_viewers(cfg, c, st, NOW)
    assert monitored(c, sid) == [1, 2, 3, 4]


def test_running_whole_season_trial_is_switched_over_without_deleting(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    del rec["want"]
    c.sonarr.monitor_season(sid, 1)
    have(c, sid, 1, 2, 3, 4)
    watching(c, rec, "u1", 1)
    follow_viewers(cfg, c, st, NOW)
    assert rec["want"] == 3 and 5 not in monitored(c, sid) and 6 not in monitored(c, sid)
    assert not [x for x in c.sonarr.calls if x[0] == "delete"]


def test_users_who_cannot_see_the_trial_have_no_say_and_stop_nothing(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    c.jellyfin.users_list.append({"Id": "kids", "Name": "kids"})
    c.jellyfin.blind = {"kids"}
    voting_over(c, rec, sid)
    watching(c, rec, "u1", 1)
    c.jellyfin.like[("jf1", "u1")] = True
    follow_viewers(cfg, c, st, NOW)
    lines = daily_decide(cfg, c, st, NOW)
    assert any("KEPT New Show (1 like / 0 dislike)" in l for l in lines) and "kids" not in rec["played"]


def test_nobody_can_see_it_postpones_instead_of_deleting(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    c.jellyfin.blind = {"u1", "u2"}
    voting_over(c, rec, sid)
    assert any("decision postponed" in l for l in daily_decide(cfg, c, st, NOW)) and rec["status"] == "active"


def test_keep_after_a_starter_trial_gets_the_rest(tmp_path):
    cfg, c, st, rec, sid = world(tmp_path)
    voting_over(c, rec, sid)
    watching(c, rec, "u1", 1)
    c.jellyfin.like[("jf1", "u1")] = True
    daily_decide(cfg, c, st, NOW)
    assert ("monitor_all", sid) in c.sonarr.calls

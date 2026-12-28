# trials

Weekly "trial shows" for a Jellyfin + Sonarr + Seerr (+ Radarr) stack. It only ever touches what it
added itself (or what an admin approved into the trials folder).

**Selection.** Every Monday it picks from Seerr's trending + popular lists, ranked half by how well a
title matches what users watch, 👍 and ♥ and half by trending position:
- up to `TRIALS_PER_WEEK` (3) **brand-new shows**: exactly one season (specials aside), premiered in the
  last `NEW_DAYS` (30) days, at least one episode out;
- with Radarr configured, up to `MOVIES_PER_WEEK` (2) **new movies**: digital release (physical if
  there is none) in the last `NEW_DAYS` days.
Nothing already in Sonarr/Radarr, rejected before, or trialled before is picked.

**Trials.** A show starts with its first `TRIAL_EPISODES` (3) episodes. As people watch, the next ones
follow: there are always `EPISODES_AHEAD` (2) more than the furthest episode anyone has started (checked
every 10 minutes, season 1 only). Requests sent to the trials folder still come whole. Everything sits in
one mixed **On Trial** library. Voting opens once the movie, or those first episodes, are in; a show also opens after `ARRIVAL_DAYS` (14) with whatever
arrived, and is dropped if nothing has. Users vote 👍/👎 on a small page for `WINDOW_DAYS` (21) days:
keep it permanently (a kept show follows future seasons too) or drop it. ♥ counts double; no vote but
finished it (3 episodes, or all there were) counts as a keep. Kept titles move to their permanent
library with everyone's watch history; dropped ones are deleted.

**Voting from the TV.** Roku / Android TV apps have no 👍/👎, so when voting opens the trial's backdrop
(or poster, if it has none) gets a "Scan to vote" QR in the corner that opens that title on the vote
page (`TRIALS_PUBLIC_URL/?t=<key>`). The original artwork is saved next to the state file (`art/`) and
put back when the trial ends. `QR_ART=0` turns this off.

Design: `docs/superpowers/specs/2026-09-25-trial-shows-design.md`.

## Run
    pip install -e ".[dev]"
    python -m pytest tests/
    python -m trials probe      # read-only API check
    python -m trials serve      # web page + scheduler

Configuration is by environment variable (see `trials/config.py`). Set `CARTOONS_ROOT` if you keep
cartoons in their own library (empty: kept cartoons go to `TV_ROOT`). `TRIALS_ENFORCE=0`
(the default) means decisions are only reported, never carried out, and new movie trials are only
listed, not added (new show trials still are). `ADMINS=name1,name2` lets those Jellyfin users
override a vote (Jellyfin administrators always can).

## Operating it

- Dry-run first. Turn on real deletions by setting `TRIALS_ENFORCE=1` in `.env` and recreating
  the container (`docker compose up -d trials`).
- **SAFETY LIMIT:** at most `MAX_DELETES_PER_RUN` (3) deletions per daily run. When more are due
  (common right after enabling enforce, or after an outage), the oldest go first, the rest wait for
  later runs, and an alert is sent - so a backlog clears itself and a bug can't wipe the library.
  To clear a reviewed backlog at once: `docker exec -e MAX_DELETES_PER_RUN=<n> trials python -m trials decide`.
- Manual `add`/`decide` via `docker exec` are safe while the service runs (state is file-locked).
- Removing the `trial` tag from a series in Sonarr (or deleting the tag) hands that show back to
  you: it's never judged again.
- Users who can't see a trial (no library access, parental rating) simply have no say in it.

import os
from dataclasses import dataclass, fields

REQUIRED = ("SEERR_URL", "SEERR_KEY", "SONARR_URL", "SONARR_KEY",
            "JELLYFIN_URL", "JELLYFIN_KEY", "JELLYFIN_PUBLIC_URL")
ENV_NAMES = {"enforce": "TRIALS_ENFORCE"}


@dataclass(frozen=True)
class Config:
    seerr_url: str
    seerr_key: str
    sonarr_url: str
    sonarr_key: str
    jellyfin_url: str
    jellyfin_key: str
    jellyfin_public_url: str
    trials_public_url: str = ""
    ntfy_url: str = "https://ntfy.sh"
    ntfy_topic: str = ""
    quality_profile: str = "HD-1080p"
    trials_per_week: int = 3
    trial_episodes: int = 3     # a weekly show starts with this many episodes; also how many finished = a like
    episodes_ahead: int = 2     # once people watch, keep this many episodes after the furthest one started
    window_days: int = 21
    new_days: int = 30          # weekly picks: shows that premiered / movies released digitally this recently
    movies_per_week: int = 2    # weekly new-movie trials (needs Radarr)
    arrival_days: int = 14
    min_free_tb: float = 1.0
    max_deletes_per_run: int = 3
    enforce: bool = False
    trials_root: str = "/data/media/trials"
    tv_root: str = "/data/media/tv"
    anime_root: str = "/data/media/anime"
    drama_root: str = "/data/media/drama"
    cartoons_root: str = ""               # animation that is not anime; empty = tv_root
    state_path: str = "/data/state.json"
    port: int = 8080
    # request trials: Seerr approvers pick these roots; movie trials need Radarr
    radarr_url: str = ""
    radarr_key: str = ""
    trials_movies_root: str = "/data/media/trials"   # movies share the trials folder: one mixed "On Trial" library
    movies_root: str = "/data/media/movies"
    admins: str = ""                      # ADMINS=name1,name2: Jellyfin usernames who can override a vote (Jellyfin admins always can)
    backups_dir: str = "/backups"         # userdata-export snapshots (read-only mount)
    qr_art: bool = True                   # put a "scan to vote" QR on trial artwork (TV apps have no 👍/👎)

    def is_admin(self, user):
        names = {n.strip().lower() for n in self.admins.split(",") if n.strip()}
        return bool(user.get("admin")) or user.get("name", "").lower() in names

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        missing = [k for k in REQUIRED if not env.get(k)]
        if missing:
            raise ValueError("missing required env: " + ", ".join(missing))
        kw = {}
        for f in fields(cls):
            raw = env.get(ENV_NAMES.get(f.name, f.name.upper()))
            if raw is None or raw == "":
                continue
            if f.type is bool:
                kw[f.name] = raw.strip().lower() in ("1", "true", "yes", "on")
            else:
                kw[f.name] = f.type(raw)
        return cls(**kw)

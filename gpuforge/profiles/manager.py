"""Game profile loading, matching and Steam library discovery."""

from __future__ import annotations

import json
import re
from pathlib import Path

from gpuforge.core import paths
from gpuforge.core.util import load_json, slugify, which, write_json

_BUILTIN = Path(__file__).parent / "builtin" / "games.json"


class ProfileError(ValueError):
    """Raised for invalid or missing profiles."""


def load_builtin() -> list[dict]:
    data = load_json(_BUILTIN, default={}) or {}
    games = data.get("games", []) if isinstance(data, dict) else []
    return [dict(game) for game in games if isinstance(game, dict)]


def load_user() -> list[dict]:
    data = load_json(paths.config_dir() / "profiles.json", default={}) or {}
    games = data.get("games", []) if isinstance(data, dict) else []
    return [dict(game) for game in games if isinstance(game, dict)]


def all_profiles() -> list[dict]:
    merged: dict[str, dict] = {}
    for game in load_builtin() + load_user():
        key = str(game.get("id") or slugify(str(game.get("name", "game"))))
        if key in merged:
            merged[key] = {**merged[key], **game}
        else:
            merged[key] = game
    return list(merged.values())


def find(query: str) -> dict | None:
    needle = query.strip().lower()
    if not needle:
        return None
    profiles = all_profiles()
    for game in profiles:
        names = [str(game.get("id", "")), str(game.get("name", ""))]
        names += [str(alias) for alias in game.get("aliases", [])]
        if any(needle == name.lower() for name in names if name):
            return game
    for game in profiles:
        names = [str(game.get("id", "")), str(game.get("name", ""))]
        names += [str(alias) for alias in game.get("aliases", [])]
        if any(needle in name.lower() for name in names if name):
            return game
    return None


def user_profile(game_id: str) -> dict | None:
    for game in load_user():
        if str(game.get("id")) == str(game_id):
            return dict(game)
    return None


def save_user_profile(profile: dict) -> Path:
    profile = dict(profile)
    profile.setdefault("id", slugify(str(profile.get("name", "game"))))
    games = load_user()
    replaced = False
    for index, game in enumerate(games):
        if game.get("id") == profile["id"]:
            games[index] = profile
            replaced = True
            break
    if not replaced:
        games.append(profile)
    payload = {"schema_version": 1, "games": games}
    return write_json(paths.config_dir() / "profiles.json", payload)


def create_profile(
    game: dict,
    recommendation: dict,
    overrides: dict | None = None,
) -> dict:
    profile = dict(game)
    profile["preset"] = recommendation.get("preset", profile.get("preset", "native"))
    profile["render"] = recommendation.get("resolution", profile.get("render", "native"))
    profile["fsr"] = bool(recommendation.get("fsr", profile.get("fsr", False)))
    profile["fsr_strength"] = recommendation.get(
        "fsr_strength", profile.get("fsr_strength", 2)
    )
    profile["gamemode"] = bool(recommendation.get("gamemode", profile.get("gamemode", True)))
    profile["mangohud"] = bool(recommendation.get("mangohud", profile.get("mangohud", True)))
    profile["gamescope"] = bool(
        recommendation.get("gamescope", profile.get("gamescope", False))
    )
    env = dict(recommendation.get("env", {}))
    env.update(profile.get("env", {}))
    profile["env"] = env
    profile["recommendation_notes"] = list(recommendation.get("notes", []))
    if overrides:
        profile.update(overrides)
    profile["verified"] = bool(profile.get("verified", False))
    return profile


# ---------------------------------------------------------------------------
# Steam library discovery
# ---------------------------------------------------------------------------


def steam_root() -> Path | None:
    candidates = [Path.home() / ".steam" / "steam", Path.home() / ".local" / "share" / "Steam"]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def parse_library_folders(text: str) -> list[Path]:
    """Minimal parser for Steam's libraryfolders.vdf."""
    paths_found: list[str] = []
    for match in re.finditer(r'"path"\s+"([^"]+)"', text):
        paths_found.append(match.group(1))
    # Newer clients also use numeric keys whose value is the path.
    for match in re.finditer(r'"\d+"\s+"([^"]+)"', text):
        candidate = match.group(1)
        if candidate.startswith("/"):
            paths_found.append(candidate)
    result: list[Path] = []
    for raw in paths_found:
        path = Path(raw)
        if path not in result:
            result.append(path)
    return result


def library_folders() -> list[Path]:
    root = steam_root()
    if not root:
        return []
    folders: list[Path] = [root]
    vdf = root / "steamapps" / "libraryfolders.vdf"
    if vdf.exists():
        try:
            text = vdf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        for folder in parse_library_folders(text):
            if folder not in folders:
                folders.append(folder)
    return folders


def installed_games() -> dict[str, dict]:
    games: dict[str, dict] = {}
    for folder in library_folders():
        steamapps = folder / "steamapps"
        if not steamapps.exists():
            continue
        for manifest in steamapps.glob("appmanifest_*.acf"):
            try:
                text = manifest.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            appid_match = re.search(r'"appid"\s+"(\d+)"', text)
            name_match = re.search(r'"name"\s+"([^"]+)"', text)
            dir_match = re.search(r'"installdir"\s+"([^"]+)"', text)
            if not appid_match:
                continue
            appid = appid_match.group(1)
            games[appid] = {
                "appid": appid,
                "name": name_match.group(1) if name_match else f"App {appid}",
                "installdir": dir_match.group(1) if dir_match else "",
                "path": str(steamapps / "common" / (dir_match.group(1) if dir_match else "")),
                "manifest": str(manifest),
            }
    return games


def steam_executable() -> str | None:
    return which("steam") or which("/usr/games/steam")


def resolve_launch(profile: dict, installed: dict[str, dict] | None = None) -> list[str] | None:
    """Return a launch argv for a profile, or None if the game is not installed."""
    installed = installed if installed is not None else installed_games()
    appid = profile.get("steam_appid")
    if appid is not None:
        appid_str = str(appid)
        if appid_str in installed:
            steam = steam_executable()
            if steam:
                return [steam, "-applaunch", appid_str]
        # Even if the manifest is missing, Steam may still own the title.
        steam = steam_executable()
        if steam and not installed:
            return [steam, "-applaunch", appid_str]
    for executable in profile.get("executables", []):
        candidate = Path(str(executable)).expanduser()
        if candidate.is_file():
            return [str(candidate)]
        found = which(str(executable))
        if found:
            return [found]
    return None


def validate_profile(profile: dict) -> list[str]:
    problems: list[str] = []
    if not profile.get("id"):
        problems.append("missing id")
    if not profile.get("name"):
        problems.append("missing name")
    preset = str(profile.get("preset", "native"))
    if preset not in {
        "ultra_performance",
        "extreme_performance",
        "performance",
        "balanced",
        "quality",
        "native",
    }:
        problems.append(f"unknown preset {preset!r}")
    render = str(profile.get("render", "native"))
    if render != "native" and not re.match(r"^\d+x\d+$", render):
        problems.append(f"invalid render resolution {render!r}")
    return problems


def export_json(profiles: list[dict]) -> str:
    return json.dumps({"schema_version": 1, "games": profiles}, indent=2)

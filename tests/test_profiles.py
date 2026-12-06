from __future__ import annotations

from pathlib import Path

from gpuforge.profiles.manager import (
    all_profiles,
    create_profile,
    find,
    installed_games,
    load_builtin,
    parse_library_folders,
    resolve_launch,
    save_user_profile,
    user_profile,
    validate_profile,
)


def test_builtin_profiles_are_valid_and_unique():
    games = load_builtin()
    assert len(games) >= 9
    ids = [game["id"] for game in games]
    assert len(ids) == len(set(ids))
    for game in games:
        assert not validate_profile(game), f"{game['id']}: {validate_profile(game)}"


def test_find_by_alias_and_name():
    assert find("GTA IV")["id"] == "gta4"
    assert find("gta 5")["id"] == "gta5"
    assert find("counter-strike 2")["id"] == "cs2"
    assert find("does not exist") is None


def test_create_profile_applies_recommendation_and_overrides():
    game = find("gta4")
    recommendation = {
        "preset": "balanced",
        "resolution": "1024x576",
        "fsr": True,
        "fsr_strength": 3,
        "gamemode": True,
        "mangohud": False,
        "gamescope": True,
        "env": {"MESA_SHADER_CACHE_MAX_SIZE": "4G"},
        "notes": ["test note"],
    }
    profile = create_profile(game, recommendation, overrides={"mangohud": True})
    assert profile["preset"] == "balanced"
    assert profile["render"] == "1024x576"
    assert profile["fsr_strength"] == 3
    assert profile["mangohud"] is True
    assert profile["env"]["MESA_SHADER_CACHE_MAX_SIZE"] == "4G"
    assert profile["recommendation_notes"] == ["test note"]


def test_validate_profile_catches_bad_values():
    problems = validate_profile({"id": "x", "name": "X", "preset": "turbo", "render": "big"})
    assert any("preset" in problem for problem in problems)
    assert any("resolution" in problem for problem in problems)
    assert validate_profile({"name": "X"})
    assert validate_profile({"id": "x"})


def test_parse_library_folders():
    text = '''"libraryfolders"
{
    "0"
    {
        "path" "/home/user/.local/share/Steam"
    }
    "1"
    {
        "path" "/games/SteamLibrary"
    }
}'''
    folders = parse_library_folders(text)
    assert Path("/home/user/.local/share/Steam") in folders
    assert Path("/games/SteamLibrary") in folders


def test_installed_games_parses_manifest(tmp_path, monkeypatch):
    steamapps = tmp_path / "steamapps"
    steamapps.mkdir()
    (steamapps / "appmanifest_271590.acf").write_text(
        '"AppState"\n{\n  "appid" "271590"\n  "name" "Grand Theft Auto V"\n  "installdir" "Grand Theft Auto V"\n}\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(
        "gpuforge.profiles.manager.library_folders", lambda: [tmp_path]
    )
    games = installed_games()
    assert games["271590"]["name"] == "Grand Theft Auto V"
    assert games["271590"]["installdir"] == "Grand Theft Auto V"


def test_resolve_launch_uses_steam(monkeypatch):
    monkeypatch.setattr(
        "gpuforge.profiles.manager.steam_executable", lambda: "/usr/games/steam"
    )
    profile = {"steam_appid": 271590}
    assert resolve_launch(profile, installed={"271590": {"name": "GTA V"}}) == [
        "/usr/games/steam",
        "-applaunch",
        "271590",
    ]


def test_save_and_load_user_profile(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    profile = {
        "id": "gta4",
        "name": "Grand Theft Auto IV",
        "preset": "quality",
        "render": "1280x720",
        "env": {},
    }
    path = save_user_profile(profile)
    assert path.exists()
    loaded = user_profile("gta4")
    assert loaded["preset"] == "quality"
    merged = {game["id"]: game for game in all_profiles()}
    assert merged["gta4"]["render"] == "1280x720"
    assert merged["gta4"]["preset"] == "quality"


def test_resolve_launch_returns_none_when_absent():
    # With a non-empty library that does not contain the appid, and no executable,
    # there is nothing to launch.
    assert (
        resolve_launch(
            {"steam_appid": 999999, "executables": ["/no/such/game"]},
            installed={"1": {"name": "Something Else"}},
        )
        is None
    )

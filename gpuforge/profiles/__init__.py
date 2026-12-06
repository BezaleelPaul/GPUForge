"""Game profile management."""

from gpuforge.profiles.manager import (
    ProfileError,
    all_profiles,
    create_profile,
    find,
    installed_games,
    library_folders,
    load_builtin,
    load_user,
    resolve_launch,
    save_user_profile,
    steam_root,
    user_profile,
    validate_profile,
)

__all__ = [
    "ProfileError",
    "all_profiles",
    "create_profile",
    "find",
    "installed_games",
    "library_folders",
    "load_builtin",
    "load_user",
    "resolve_launch",
    "save_user_profile",
    "steam_root",
    "user_profile",
    "validate_profile",
]

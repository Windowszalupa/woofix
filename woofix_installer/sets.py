"""Woofix program sets (PLAN.md, «Наборы Woofix»), Void packages only.

Every name was checked against the Void repositories on 2026-12-08 with a
dry run of xbps-install. Discord and msttcorefonts are restricted in Void
(no binary package), so they are not here; Flathub programs come later
from the «Наборы» app, xbps cannot depend on them.
"""

from __future__ import annotations

from dataclasses import dataclass

NONFREE = "void-repo-nonfree"
MULTILIB = ("void-repo-multilib", "void-repo-multilib-nonfree")
# 32-bit userland for Steam and Wine, as the steam package README asks.
STEAM_32BIT = ("libgcc-32bit", "libstdc++-32bit", "libdrm-32bit", "libglvnd-32bit")


@dataclass(frozen=True)
class ProgramSet:
    id: str
    title: str
    summary: str
    packages: tuple[str, ...]
    repos: tuple[str, ...] = ()
    nonfree: bool = False


SETS = (
    ProgramSet("games", "Игры", "Steam, Lutris, Wine, MangoHud, gamescope, геймпады",
               ("steam", "lutris", "protontricks", "wine", "winetricks", "gamemode",
                "MangoHud", "gamescope", "antimicrox", *STEAM_32BIT),
               repos=(NONFREE, *MULTILIB), nonfree=True),
    ProgramSet("media", "Музыка и видео", "Strawberry, VLC, HandBrake, EasyEffects",
               ("strawberry", "vlc", "handbrake", "yt-dlp", "easyeffects")),
    ProgramSet("stream", "Стриминг и запись", "OBS, повтор 30 секунд, шумодав, Moonlight",
               ("obs", "v4l2loopback", "gpu-screen-recorder", "easyeffects", "streamlink",
                "chatterino2", "moonlight-qt")),
    ProgramSet("chat", "Общение", "Telegram, Element, Mumble, Thunderbird, KDE Connect",
               ("telegram-desktop", "element-desktop", "mumble", "thunderbird", "kdeconnect")),
    ProgramSet("studio", "Монтаж и звук", "Kdenlive, Shotcut, Audacity, Ardour, LMMS",
               ("kdenlive", "shotcut", "audacity", "ardour", "lmms")),
    ProgramSet("art", "Рисование и 3D", "Krita, GIMP, Inkscape, Blender, darktable",
               ("krita", "gimp", "inkscape", "blender", "darktable", "libwacom")),
    ProgramSet("office", "Учёба и офис", "LibreOffice, Xournal++, Anki, Calibre, Foliate",
               ("libreoffice", "libreoffice-i18n-ru", "xournalpp", "anki", "calibre", "foliate")),
    ProgramSet("dev", "Разработка", "git, Code - OSS, Python, gcc, podman",
               ("git", "vscode", "python3", "gcc", "make", "podman")),
    ProgramSet("privacy", "Приватность", "KeePassXC, Syncthing, WireGuard, OpenVPN",
               ("keepassxc", "syncthing", "NetworkManager-openvpn", "wireguard-tools")),
)
BY_ID = {s.id: s for s in SETS}


def resolve(ids: list[str], gpu: str | None = None) -> tuple[list[str], list[str]]:
    """(repository packages to add first, packages to install) for the sets.

    gpu is "intel", "amd", "nvidia" or None; games on Mesa need the 32-bit
    Mesa drivers, NVIDIA brings its own 32-bit libraries with the driver.
    """
    repos: list[str] = []
    pkgs: list[str] = []
    for set_id in ids:
        s = BY_ID[set_id]
        repos += [r for r in s.repos if r not in repos]
        pkgs += [p for p in s.packages if p not in pkgs]
    if "games" in ids and gpu in ("intel", "amd", None):
        pkgs.append("mesa-dri-32bit")
    return repos, pkgs

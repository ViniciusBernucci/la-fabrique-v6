"""Prove locality before opening the factory's SQLite files."""
import ctypes
import os
from pathlib import Path
import re
import stat


def local_path(value):
    path = Path(value)
    if not path.is_absolute() or ".." in path.parts:
        raise ValueError("Banco requer caminho absoluto")
    if os.name == "nt":
        if not re.fullmatch(r"[A-Za-z]:", path.drive):
            raise ValueError("Destino UNC ou de dispositivo bloqueado")
        if any(":" in part for part in path.parts[1:]):
            raise ValueError("Fluxo alternativo bloqueado")
        if ctypes.windll.kernel32.GetDriveTypeW(path.anchor) != 3:
            raise ValueError("Volume local fixo não comprovado")
    for candidate in (*reversed(path.parents), path):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            raise ValueError("Redirecionamento de caminho bloqueado")
        if stat.S_ISREG(info.st_mode) and info.st_nlink != 1:
            raise ValueError("Arquivo com múltiplos vínculos bloqueado")
    if os.name != "nt":
        mounts = Path("/proc/self/mountinfo")
        if not mounts.is_file():
            raise ValueError("Prova de volume local indisponível")
        matches = []
        for line in mounts.read_text().splitlines():
            before, after = line.split(" - ", 1)
            mount = Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), before.split()[4]))
            if path.is_relative_to(mount):
                matches.append((len(mount.parts), after.split()[0]))
        if not matches or max(matches)[1] not in {"ext4","ext3","xfs","btrfs","tmpfs","ramfs","f2fs"}:
            raise ValueError("Tipo de volume local não comprovado")
    return path


def checked_database(value):
    path = local_path(value)
    for suffix in ("-wal", "-shm", "-journal"):
        local_path(str(path) + suffix)
    return path

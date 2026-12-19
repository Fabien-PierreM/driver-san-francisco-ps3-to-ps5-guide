# Préparation PS5 headless via les modules GPL de Recompiler Studio (Michele Media).
# Le code source du studio est téléchargé et vérifié (SHA-256 officiel) puis les
# entrées natives sont restaurées depuis l'EXE officiel via restore_inputs.py.
from __future__ import annotations
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

SOURCE_URL = ("https://raw.githubusercontent.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-RELEASES/"
              "4ce6a279fcee6217abed7a9adf847619233e3162/Recompiler-Studio-v1.0-source.zip")
SOURCE_ROOT = "Recompiler-Studio-v1.0-source"
OFFICIAL_EXE_URL = ("https://github.com/Michele-M-Media/PS3-TO-PS5-RECOMPILER-RELEASES/releases/"
                    "download/v1.0/Recompiler-Studio.exe")
OFFICIAL_EXE_SHA256 = "b058b5be3fc9beb73807f5bfdd7269942af2350b104353256ffd9c751087327c"


class StudioError(RuntimeError):
    pass


def _sha256(path: Path) -> str:
    return hashlib.file_digest(path.open("rb"), "sha256").hexdigest()


def ensure_studio(root: Path, log=print) -> Path:
    """Renvoie la racine du code source GPL du studio, téléchargée si absente."""
    root = Path(root)
    studio = root / SOURCE_ROOT
    if (studio / "studio_core.py").is_file():
        return studio
    root.mkdir(parents=True, exist_ok=True)
    archive = root / "studio-source.zip"
    if not archive.is_file():
        import urllib.request
        log("téléchargement du code source GPL de Recompiler Studio…")
        urllib.request.urlretrieve(SOURCE_URL, archive)
        digest = hashlib.sha256(archive.read_bytes()).hexdigest()
        log(f"sha256 archive : {digest}")
    with zipfile.ZipFile(archive) as bundle:
        bundle.extractall(root)
    if not (studio / "studio_core.py").is_file():
        raise StudioError("L'archive source ne contient pas studio_core.py.")
    return studio


def restore_native_inputs(studio: Path, exe_path: Path | None, log=print) -> None:
    """Restaure les entrées natives (runtime.elf, libc.prx, studio-eboot.exe…) si absentes."""
    assets = studio / "assets"
    if (assets / "native/runtime.elf").is_file() and (assets / "native/libc.prx").is_file():
        return
    exe_path = Path(exe_path) if exe_path else studio.parent / "Recompiler-Studio.exe"
    if not exe_path.is_file():
        import urllib.request
        log("téléchargement de l'EXE officiel (entrée des composants natifs)…")
        urllib.request.urlretrieve(OFFICIAL_EXE_URL, exe_path)
    digest = _sha256(exe_path)
    if digest != OFFICIAL_EXE_SHA256:
        raise StudioError(f"L'EXE officiel ne correspond pas à l'empreinte attendue ({digest}).")
    log("restauration des entrées natives depuis l'EXE vérifié…")
    result = subprocess.run([sys.executable, "-B", "restore_inputs.py", str(exe_path)],
                            cwd=str(studio), capture_output=True, timeout=900)
    output = (result.stdout + result.stderr).decode(errors="replace")
    log(output[-500:])
    if result.returncode != 0 or not (assets / "native/runtime.elf").is_file():
        raise StudioError("La restauration des entrées natives a échoué.")


def prepare_ps5_title(dump: Path, settings: dict, studio_root: Path, destination: Path | None,
                      log=print, inplace: bool | None = None) -> Path:
    """Chaîne ps3_firmware.for_title + studio_core.install_edition avec les réglages sauvegardés."""
    dump = Path(dump)
    studio = Path(studio_root)
    restore_native_inputs(studio, None, log)
    sys.path.insert(0, str(studio))
    try:
        import yaml  # noqa: F401  (les modules du studio importent yaml eux-mêmes)
        import studio_core as core
        import studio_pkg as pkg
        import studio_firmware as ps3_firmware
        from backend.prepare_dump import inspect

        ps5 = settings["ps5"]
        flags = dict(ps5["flags"])
        options = dict(ps5["options"])
        details = inspect(dump)
        options.setdefault("title", details["title"])
        inplace = flags["inplace"] if inplace is None else inplace
        destination = dump if inplace else Path(destination or dump.parent / (details["title_id"] + "-ps5"))
        profiles = {name: deepcopy(profile) for name, profile in ps5["profils"].items()}
        art = {key: None for key in ("icon0", "pic0", "pic1", "snd0", "update_bundle")}
        patches = (None, None)
        progress = log

        with TemporaryDirectory(prefix=".auto-builder-", dir=dump.parent) as temporary:
            firmware = ps3_firmware.for_title(dump, None, Path(ps5["firmware"]["pup_local"]), progress)
            log(f"dev_flash prêt : {firmware}")
            installed = None
            index = None if installed else pkg.update_index(dump)
            if index:
                source = installed or pkg.private_game(dump, details["title_id"])
                bundle = Path(temporary) / "update"
                core.pack(dump, source, bundle, include=index)
                art["update_bundle"] = bundle
            core.install_edition(dump, None, firmware, None, destination, inplace,
                                 tuple(profiles.values()), options, art, progress, patches)
        log(f"titre PS5 préparé : {destination}")
        return destination
    finally:
        sys.path.remove(str(studio))

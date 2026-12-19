# Re-signature retail des SELF PS3 (EBOOT.BIN / *.self / *.sprx) via scetool.
from __future__ import annotations
import subprocess
import tempfile
from pathlib import Path


class ResignError(RuntimeError):
    pass


def _run(scetool: Path, args, work: Path):
    # scetool charge ses clés/DLL relativement au dossier parent de tool/ ; un cwd différent le fait planter.
    relative = str(scetool)  # chemin absolu ; le cwd doit rester le dossier parent de tool/.
    result = subprocess.run([relative, *args], cwd=str(scetool.parent.parent),
                            capture_output=True, timeout=600)
    output = (result.stdout + result.stderr).decode(errors="replace")
    if result.returncode != 0:
        raise ResignError(f"scetool a échoué : {output[-400:]}")
    return output


def _forward(path: Path) -> str:
    # scetool avale les barres obliques inverses : on passe des chemins POSIX.
    return str(path).replace("\\", "/")


def resign_self(path: Path, scetool: Path, options: dict, log=print) -> None:
    """Déchiffre puis rechiffre un SELF en retail (key revision 0A) et vérifie l'aller-retour."""
    scetool = Path(scetool)
    work = Path(tempfile.mkdtemp(prefix="resign-"))
    try:
        elf = work / (path.name + ".elf")
        retry = work / path.name
        check = work / (path.name + ".check")
        _run(scetool, ["-d", _forward(path), _forward(elf)], work)
        if elf.read_bytes()[:4] != b"\x7fELF":
            raise ResignError(f"{path.name} : déchiffrement invalide (pas un ELF).")
        args = [
            "-0", "SELF", "-1", "TRUE",
            "-2", options.get("key_revision", "0A"),
            "-3", options.get("auth_id", "1010000001000003"),
            "-4", options.get("vendor_id", "01000002"),
            "-5", options.get("self_type", "APP"),
            "-A", options.get("app_version", "0001000000000000"),
            "-6", options.get("fw_version", "0003005500000000"),
            "-e", _forward(elf), _forward(retry),
        ]
        _run(scetool, args, work)
        _run(scetool, ["-d", _forward(retry), _forward(check)], work)
        if check.read_bytes() != elf.read_bytes():
            raise ResignError(f"{path.name} : la re-signature ne redéchiffre pas à l'identique.")
        data = retry.read_bytes()
        path.write_bytes(data)
        log(f"re-signé {path.name} ({len(data)} octets, retail {options.get('key_revision', '0A')})")
    finally:
        for leftover in work.glob("*"):
            leftover.unlink(missing_ok=True)
        work.rmdir()


def resign_tree(dump: Path, scetool: Path, options: dict, log=print) -> int:
    """Re-signe EBOOT.BIN, tous les *.self et *.sprx du dump. Renvoie le nombre traité."""
    game = dump / "PS3_GAME"
    targets = [game / "USRDIR/EBOOT.BIN"]
    targets += [p for pattern in ("*.self", "*.sprx") for p in sorted(game.rglob(pattern))]
    count = 0
    for path in targets:
        if not path.is_file():
            continue
        if path.open("rb").read(128)[124:128] == bytes.fromhex("00000004"):
            continue  # SELF déjà retail standard : rien à faire.
        resign_self(path, scetool, options, log)
        count += 1
    return count

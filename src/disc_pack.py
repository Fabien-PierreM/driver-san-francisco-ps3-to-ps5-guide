# Finalisation du dump PS3 : squelette disque, PARAM.SFO (HG->DG), PS3_DISC.SFB, ISO optionnel.
from __future__ import annotations
import shutil
import struct
import subprocess
from pathlib import Path


def sfo_entries(data: bytes):
    magic, _version, keys, values, count = struct.unpack_from("<4s4I", data, 0)
    if magic != b"\0PSF":
        raise ValueError("PARAM.SFO invalide.")
    for index in range(count):
        key_off, fmt, length, _reserved, value_off = struct.unpack_from("<HHIII", data, 20 + index * 16)
        start = keys + key_off
        end = data.find(b"\0", start, values)
        yield (fmt, start, end, values + value_off, length)


def read_sfo(path: Path) -> dict:
    data = Path(path).read_bytes()
    result = {}
    for fmt, start, end, value, length in sfo_entries(data):
        if fmt == 0x0204:
            result[data[start:end].decode("ascii")] = data[value:value + length].split(b"\0", 1)[0].decode("utf-8")
    return result


def patch_category_hdd(path: Path) -> None:
    """Passe CATEGORY de HG (jeu disque) à DG (jeu disque dur) pour l'installation locale."""
    data = bytearray(Path(path).read_bytes())
    patched = False
    for fmt, start, end, value, length in sfo_entries(bytes(data)):
        if fmt != 0x0204:
            continue
        key = bytes(data[start:end]).decode("ascii")
        if key == "CATEGORY" and bytes(data[value:value + 2]) == b"HG":
            data[value:value + 2] = b"DG"
            patched = True
    if not patched:
        raise ValueError("CATEGORY HG introuvable dans PARAM.SFO.")
    Path(path).write_bytes(bytes(data))


def build_disc(dump: Path, title_id: str, template: Path | None, log=print) -> Path:
    """Construit le dossier disque PS3 complet (PS3_DISC.SFB + PS3_GAME + PS3_UPDATE)."""
    dump = Path(dump)
    if template and Path(template).is_dir():
        shutil.copytree(template, dump, dirs_exist_ok=True, copy_function=shutil.copyfile)
        log(f"squelette copié depuis {template}")
    game = dump / "PS3_GAME"
    (game / "USRDIR").mkdir(parents=True, exist_ok=True)
    sfb = dump / "PS3_DISC.SFB"
    if sfb.is_file():
        data = bytearray(sfb.read_bytes())
        disk_id = f"{title_id[:4]}-{title_id[4:]}".encode("ascii")
        index = data.find(b"NPUB-00000")
        if index >= 0 and len(disk_id) == 10:
            data[index:index + 10] = disk_id
            sfb.write_bytes(bytes(data))
            log(f"PS3_DISC.SFB : identifiant disque -> {disk_id.decode()}")
    sfo = game / "PARAM.SFO"
    if sfo.is_file():
        patch_category_hdd(sfo)
        log("PARAM.SFO : CATEGORY -> DG")
    return dump


def make_iso(dump: Path, output: Path, makeps3iso: Path, log=print) -> Path:
    """Génère l'ISO PS3 du dump via makeps3iso (Estwald), en réponse 'n' (pas de split)."""
    output = Path(output)
    partial = output.with_name(output.stem + ".partial.iso")
    if partial.exists():
        partial.unlink()
    if output.exists():
        raise FileExistsError(f"{output} existe déjà.")
    result = subprocess.run([str(makeps3iso), str(dump), str(partial)],
                            input=b"n\r\n\r\n", capture_output=True, timeout=3600)
    if result.returncode != 0 or not partial.is_file():
        raise RuntimeError(f"makeps3iso a échoué : {result.stdout[-400:]!r} {result.stderr[-200:]!r}")
    partial.rename(output)
    log(f"ISO écrit : {output} ({output.stat().st_size} octets)")
    return output

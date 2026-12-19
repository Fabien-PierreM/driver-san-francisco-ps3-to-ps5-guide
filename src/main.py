# Copyright (C) 2026 Fabien-Pierre MAIRESSE
#
# Redistribution and use in source and binary forms, with or without modification,
# are permitted provided that the following conditions are met:
# 1. Redistributions of source code must retain the above copyright notice, this
#    list of conditions and the following disclaimer.
# 2. Redistributions in binary form must reproduce the above copyright notice,
#    this list of conditions and the following disclaimer in the documentation
#    and/or other materials provided with the distribution.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS"
# AND ANY EXPRESS OR IMPLIED WARRANTIES ARE DISCLAIMED.
#
# DISCLAIMER: this project only orchestrates third-party utilities. No game data,
# package, license, key, firmware image or proprietary tool is distributed here.

# Chaîne : PKG -> dump PS3 (déchiffrement, re-signature, SFO/SFB) -> titre PS5 (studio GPL)
#          -> FPKG (PS5Upload) -> envoi + installation PS5 (MCP PS5Upload, optionnel).
from __future__ import annotations
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ps3_pkg import Ps3Pkg, resolve_pkgkey, save_key_cache, load_key_cache  # noqa: E402
from resign_self import resign_tree  # noqa: E402
from disc_pack import build_disc, make_iso, read_sfo, patch_category_hdd  # noqa: E402
import studio_headless  # noqa: E402


def log(message: str) -> None:
    print(f"[builder] {message}", flush=True)


def load_settings(path: Path) -> dict:
    settings = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    settings.setdefault("builder", {})
    settings["builder"]["root"] = str(ROOT)
    # Cache local des clés propres à l'utilisateur : hors du projet/dépôt.
    settings["builder"].setdefault("key_cache", str(Path.home() / ".driver-ps5-auto-builder" / "pkgkeys.json"))
    return settings


def check_pup(path: Path, settings: dict) -> Path:
    firmware = settings["ps5"]["firmware"]
    expected_size = firmware.get("taille_attendue")
    expected_md5 = firmware.get("md5_attendu")
    if not Path(path).is_file():
        raise FileNotFoundError(f"Firmware PS3 introuvable : {path}")
    size = Path(path).stat().st_size
    digest = hashlib.md5(Path(path).open("rb").read()).hexdigest()
    if expected_size and size != expected_size:
        raise ValueError(f"PS3UPDAT.PUP : taille inattendue ({size}).")
    if expected_md5 and digest != expected_md5:
        raise ValueError(f"PS3UPDAT.PUP : empreinte MD5 inattendue ({digest}).")
    log(f"firmware 4.93 vérifié ({size} octets)")
    return Path(path)


def step_dump(pkg_path: Path, rap_path: Path, dump: Path, settings: dict, log=log, pkgkey_override=None) -> Path:
    """Étape 1 : PKG chiffré -> dump PS3 complet, re-signé retail."""
    dump = Path(dump)
    if dump.exists() and any(dump.iterdir()):
        raise FileExistsError(f"Le dossier de dump {dump} n'est pas vide.")
    content_id = read_pkg_content_id(pkg_path)
    key = resolve_pkgkey(content_id, settings, pkgkey_override)
    package = Ps3Pkg(pkg_path, key)
    log(f"PKG {package.content_id} · {package.entry_count} entrées")
    build_disc(dump, guess_title_id(content_id), settings["ps3"].get("template_dump"), log)
    package.extract(dump, log)
    sfo = dump / "PS3_GAME/PARAM.SFO"
    title_id = read_sfo(sfo)["TITLE_ID"] if sfo.is_file() else guess_title_id(content_id)
    if sfo.is_file():
        patch_category_hdd(sfo)
        log("PARAM.SFO : CATEGORY -> DG")
    # La table d'entrées du PKG place parfois les fichiers de licence hors du dump :
    # le RAP fourni est conservé à côté du dump pour référence (le dump LICDIR reste source de vérité).
    if rap_path and Path(rap_path).is_file():
        keep = dump / (Path(rap_path).stem + ".rap.reference")
        shutil.copyfile(rap_path, keep)
        log(f"RAP conservé pour référence : {keep.name}")
    resign_tree(dump, Path(settings["ps3"]["scetool"]), settings["ps3"]["resign"], log)
    log(f"dump PS3 prêt : {dump} (title {title_id})")
    return dump


def read_pkg_content_id(pkg_path: Path) -> str:
    with Path(pkg_path).open("rb") as handle:
        header = handle.read(128)
    return header[48:84].split(b"\0", 1)[0].decode("ascii")


def guess_title_id(content_id: str) -> str:
    import re
    found = re.search(r"[A-Z]{4}\d{5}", content_id)
    if found:
        return found.group(0)
    raise ValueError(f"Impossible de déduire le TITLE_ID depuis {content_id}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Prépare le titre de Driver: San Francisco (NPEB00632) pour Recompiler Studio.")
    parser.add_argument("--settings", default=str(ROOT / "settings" / "driver-san-francisco.json"))
    parser.add_argument("--pkg", required=True, help="PKG PS3 (ex. xDVT…NPEB00632….pkg)")
    parser.add_argument("--rap", help="Fichier RAP de licence (16 octets)")
    parser.add_argument("--work", default=r"C:/PS3toPS5/work", help="Dossier de travail")
    parser.add_argument("--iso", action="store_true", help="Produire aussi l'ISO PS3")
    parser.add_argument("--ps5-title-only", action="store_true", help="Arrêter après le titre PS5")
    parser.add_argument("--send", action="store_true", help="Envoyer et installer le FPKG indiqué via PS5Upload (MCP)")
    parser.add_argument("--fpkg", help="Chemin vers le FPKG déjà créé dans PS5Upload")
    parser.add_argument("--ps5upload-exe", help="Chemin de ps5upload-desktop.exe")
    parser.add_argument("--studio-root", default=str(ROOT / "studio"), help="Racine du code GPL du studio")
    parser.add_argument("--pkgkey", help=argparse.SUPPRESS)
    options = parser.parse_args()

    settings = load_settings(Path(options.settings))
    work = Path(options.work)
    pkg_path, rap_path = Path(options.pkg), Path(options.rap) if options.rap else None
    dump = work / "AutoBuilder-Dump"

    # Étape 0 : firmware PS3 4.93 officiel (téléchargé une fois, vérifié à chaque run).
    pup = Path(settings["ps5"]["firmware"]["pup_local"])
    if not pup.is_file():
        raise FileNotFoundError(f"Télécharge le firmware officiel Sony 4.93 vers {pup} (voir README).")
    check_pup(pup, settings)

    # Étape 1 : PKG -> dump PS3.
    log("== Étape 1 : extraction et re-signature du PKG PS3")
    step_dump(pkg_path, rap_path, dump, settings, pkgkey_override=options.pkgkey)

    # Étape 2 (optionnelle) : ISO PS3.
    if options.iso:
        log("== Étape 2 : ISO PS3")
        make_iso(dump, work / "Driver San Francisco [NPEB00632].iso",
                 Path(settings["ps3"]["makeps3iso"]), log)

    # Étape 3 : dump -> titre PS5 (moteur GPL de Recompiler Studio, réglages sauvegardés).
    log("== Étape 3 : préparation du titre PS5")
    studio = studio_headless.ensure_studio(Path(options.studio_root), log)
    studio_headless.prepare_ps5_title(dump, settings, studio, None, log)
    if options.ps5_title_only:
        return 0

    # Étape 4 (facultative) : envoyer un FPKG créé séparément dans PS5Upload.
    if options.send:
        if not options.fpkg:
            parser.error("--send exige --fpkg <chemin-vers-le-paquet-déjà-créé>")
        log("== Étape 4 : envoi et installation du FPKG existant via PS5Upload")
        from ps5upload_mcp import Ps5UploadMcp
        fpkg = Path(options.fpkg)
        if not fpkg.is_file():
            raise FileNotFoundError(f"FPKG introuvable : {fpkg}")
        client = Ps5UploadMcp(settings["ps5upload"]["mcp"])
        client.connect()
        log("outils PS5Upload : " + ", ".join(t["name"] for t in client.tools()))
        result = client.send_and_install(str(fpkg))
        log(result)
        log("Requête d'installation envoyée ; vérifie le résultat sur la console.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

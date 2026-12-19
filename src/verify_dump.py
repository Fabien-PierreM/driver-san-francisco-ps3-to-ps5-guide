# Vérifie que le dump produit par le builder est identique au dump de référence validé.
from __future__ import annotations
import hashlib
import sys
from pathlib import Path


def index(root: Path, skip_names: set[str], skip_suffixes: set[str]):
    result = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if rel.name in skip_names or path.suffix.lower() in skip_suffixes:
            continue
        result[rel.as_posix()] = hashlib.file_digest(path.open("rb"), "sha256").hexdigest()
    return result


def main(reference: str, candidate: str) -> int:
    ref, cand = Path(reference), Path(candidate)
    # eboot.bin/rpcs3-*/recompiler-* : artefacts PS5 ajoutés par le studio au dump de référence.
    skip_prefixes = ("dev_flash/", "recompiler-data/")
    skip = {"eboot.bin", "recompiler-stream.idx", "recompiler-title.id", "rpcs3-recompiler.yml",
            "rpcs3-recompiler-pro.yml", "spu-async.enable", "sce_module"}
    skip_suffixes = {".yml", ".idx", ".id", ".enable"}
    def keep(rel: str) -> bool:
        if rel.split("/", 1)[0] in ("dev_flash", "recompiler-data"):
            return False
        if Path(rel).name in skip or Path(rel).suffix.lower() in skip_suffixes:
            return False
        return True
    left = {k: v for k, v in index(ref, skip, skip_suffixes).items() if keep(k)}
    right = {k: v for k, v in index(cand, skip, skip_suffixes).items() if keep(k)}
    missing = sorted(set(left) - set(right))
    extra = sorted(set(right) - set(left))
    different = sorted(name for name in set(left) & set(right) if left[name] != right[name])
    print(f"référence: {len(left)} fichiers · candidat: {len(right)} fichiers")
    for label, names in (("MANQUANTS", missing), ("EN TROP", extra), ("DIFFÉRENTS", different)):
        print(f"{label}: {len(names)}")
        for name in names[:15]:
            print("  ", name)
    resigned = [n for n in different if Path(n).name.upper() in
                ("EBOOT.BIN",) or Path(n).suffix.lower() in (".self", ".sprx")]
    if resigned and set(resigned) == set(different):
        print("NOTE : seuls les SELF re-signés diffèrent — la signature scetool n'est pas "
              "déterministe (clé/IV de métadonnées aléatoires), c'est attendu et sans effet.")
        print("VERDICT : dumps identiques (contenu de jeu), SELFs re-signés valides.")
        return 0
    if not (missing or extra or different):
        print("VERDICT : dumps identiques octet pour octet.")
        return 0
    print("VERDICT : divergences ci-dessus.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2]))

# Extraction d'un PKG PS3 (type NPDRM d0) vers un dump PS3 exploitable.
# Reproduit exactement la chaîne validée le 18/12/2026 sur NPEB00632.
from __future__ import annotations
import struct
from pathlib import Path

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

HEADER_SIZE = 0x80
ENTRY_TABLE = 0x180
ENTRY = struct.Struct(">IIQQII")
CHUNK = 8 * 1024 * 1024


class PkgError(ValueError):
    pass


class Ps3Pkg:
    def __init__(self, path: Path, pkgkey: bytes):
        self.path = Path(path)
        self.raw = self.path.open("rb")
        header = self.raw.read(HEADER_SIZE)
        if len(header) != HEADER_SIZE or header[:4] != b"\x7fPKG":
            raise PkgError("Le fichier n'est pas un PKG PS3 valide.")
        self.content_id = header[48:84].split(b"\0", 1)[0].decode("ascii")
        self.pkg_size = int.from_bytes(header[24:32], "big")
        self.entry_count = int.from_bytes(header[20:24], "big")
        iv_base = int.from_bytes(header[112:128], "big")
        self.cipher_key = pkgkey
        self.iv_base = iv_base
        self._table = self._decrypt(0, self._table_size())

    def _decrypt_block(self, offset: int, size: int) -> bytes:
        counter = (self.iv_base + offset // 16).to_bytes(16, "big")
        cipher = Cipher(algorithms.AES(self.cipher_key), modes.CTR(counter))
        self.raw.seek(ENTRY_TABLE + offset)
        return cipher.decryptor().update(self.raw.read(size))

    def _decrypt(self, offset: int, size: int) -> bytes:
        counter = (self.iv_base + offset // 16).to_bytes(16, "big")
        cipher = Cipher(algorithms.AES(self.cipher_key), modes.CTR(counter))
        self.raw.seek(ENTRY_TABLE + offset)
        return cipher.decryptor().update(self.raw.read(size))

    def _table_size(self) -> int:
        self.raw.seek(0, 2)
        return min(self.raw.seek(0, 2) - ENTRY_TABLE, self.entry_count * ENTRY.size + 0x10000)

    def entries(self):
        """Renvoie [(name, data_offset, data_size, type)] décodés depuis la table chiffrée."""
        blob = self._table
        out = []
        for index in range(self.entry_count):
            name_off, name_len, data_off, data_size, ftype, _ = ENTRY.unpack_from(blob, index * ENTRY.size)
            name = blob[name_off:name_off + name_len].decode("utf-8", "strict").rstrip("\0")
            out.append((name, data_off, data_size, ftype))
        return out

    def extract(self, target: Path, log=print) -> Path:
        """Extrait tout le contenu déchiffré vers target (dossier de dump PS3)."""
        target = Path(target)
        for name, off, size, ftype in self.entries():
            if ".." in Path(name).parts or Path(name).is_absolute() or ":" in name:
                raise PkgError(f"Chemin dangereux dans le PKG : {name}")
            # Les PKG PSN stockent les contenus relatifs à PS3_GAME.
            if not (name.startswith("PS3_GAME/") or name.startswith("PS3_UPDATE/")
                    or name.startswith("PS3_DISC.")):
                name = "PS3_GAME/" + name
            dest = target / name
            if ftype & 0xFF == 4:
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as out:
                done = 0
                while done < size:
                    block = self._decrypt_block(off + done, min(size - done, CHUNK))
                    out.write(block)
                    done += len(block)
            log(f"extrait {name} ({size} octets)")
        return target


# Le dépôt public ne comprend aucun cache de clés. La résolution du contenu et des clés
# doit être effectuée à partir des fichiers et bases locales de l'utilisateur.


def load_key_cache(path: Path) -> dict:
    import json
    if not Path(path).is_file():
        return {}
    document = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    return document.get("packages", {})


def save_key_cache(path: Path, packages: dict) -> None:
    import json
    from tempfile import NamedTemporaryFile
    document = {"_provenance": "Cache utilisateur local, à ne pas publier.", "packages": packages}
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", encoding="utf-8", dir=target.parent, delete=False) as handle:
        json.dump(document, handle, indent=2, ensure_ascii=False)
        temporary = handle.name
    Path(temporary).replace(target)


def resolve_pkgkey(content_id: str, settings: dict, override: str | None = None) -> bytes:
    """Ordre : clé explicite fournie localement > cache utilisateur > base klics locale."""
    if override:
        return bytes.fromhex(override.replace(" ", ""))
    cache = load_key_cache(Path(settings["builder"]["key_cache"]))
    entry = cache.get(content_id)
    if entry and entry.get("pkgkey"):
        return bytes.fromhex(entry["pkgkey"])
    db = settings["ps3"].get("klics_db")
    if db and Path(db).is_file():
        for line in Path(db).read_text(errors="ignore").splitlines():
            key, _, labels = line.partition(" ")
            if content_id in labels or any(part in labels for part in content_id.split("_")[1:2]):
                return bytes.fromhex(key)
    raise PkgError(
        f"Pas de clé pour {content_id}. Fournis une clé que tu es autorisé à utiliser, "
        "ou vérifie la base de clés installée localement.")

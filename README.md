# driver-ps5-auto-builder

📘 **Tutoriel complet pour d'autres ordinateurs :** [`TUTORIEL-DRIVER-SAN-FRANCISCO-NPEB00632.md`](TUTORIEL-DRIVER-SAN-FRANCISCO-NPEB00632.md)

Fournit un profil de préparation expérimental pour *Driver: San Francisco* PS3 **NPEB00632, version 01.00**. Les utilisateurs doivent fournir leurs propres entrées et outils ; aucun jeu ni fichier protégé n'est inclus.

## Chaîne automatisée

| Étape | Action | Outil |
|---|---|---|
| 0 | Vérification du firmware PS3 4.93 officiel (MD5) | fichier local vérifié |
| 1 | PKG chiffré -> dump PS3 complet (déchiffrement AES-CTR, re-signature retail des SELF, PARAM.SFO HG->DG, PS3_DISC.SFB) | `src/ps3_pkg.py` + `scetool` |
| 2 (option `--iso`) | dump -> ISO PS3 vérifié | `makeps3iso` |
| 3 | dump -> titre PS5 (eboot.bin enveloppé, dev_flash 4.93, param.json PPSA auto) | code GPL de Recompiler Studio |
| 4 | Création du FPKG dans PS5Upload (GUI, manuelle) ; envoi/installation éventuellement déclenchés via MCP | PS5Upload |

## Prérequis

- Windows x64, Python 3.13+ (ou l'EXE compilé), 60 Go d'espace libre.
- Outils à installer et chemins à adapter : `scetool.exe` (TrueAncestor), `makeps3iso.exe`, squelette PS3 et base `klics.txt`.
- `PS3UPDAT.PUP` 4.93 officiel dans `C:/PS3toPS5/input/` (téléchargeable sur playstation.com).
- PS5Upload installé et lancé (pour l'étape 4). Un environnement PS5 compatible est requis.

## Usage

```bat
:: Créer l'environnement Python et installer les dépendances :
uv venv studio-venv
uv pip install --python studio-venv/Scripts/python.exe -r requirements.txt

:: Dump + titre PS5 (le FPKG est ensuite créé manuellement dans PS5Upload) :
studio-venv/Scripts/python.exe src/main.py --pkg "C:/PS3toPS5/input/Driver.pkg" --rap "C:/PS3toPS5/input/Driver.rap" --work "C:/PS3toPS5/work" --ps5-title-only

:: Facultatif : envoyer un FPKG déjà créé dans PS5Upload :
studio-venv/Scripts/python.exe src/main.py --pkg "C:/PS3toPS5/input/Driver.pkg" --rap "C:/PS3toPS5/input/Driver.rap" --work "C:/PS3toPS5/work" --send --fpkg "C:/PS3toPS5/work/Driver.pkg"
```

## Validation effectuée (18/12/2026)

- Étape 1 rejouée sur le PKG réel : `python src\verify_dump.py "H:\PS5-Preparation\Driver-NPEB00632" "H:\PS5-Preparation\AutoBuilder-Test"`
  → **VERDICT : dumps identiques** (425 fichiers de jeu identiques octet pour octet ; seuls les 4 SELF
  re-signés diffèrent — signature scetool non déterministe, sans effet ; les 6 « manquants » sont les
  artefacts PS5 ajoutés en étape 3 : sce_sys, sce_module).
- Modules GPL du studio importés et `inspect()` validés sur le dump : NPEB00632 · DRIVER San Francisco · 01.00.
- Entrées natives restaurées depuis l'EXE officiel vérifié (SHA-256) : runtime.elf, libc.prx, studio-eboot.exe, spu-llvm-emitter.elf.
- Toute la procédure et les résultats de validation sont documentés dans le tutoriel. Ne pas présenter la préparation ou l'installation à 100 % comme une preuve de compatibilité complète : le lancement jusqu'au menu principal n'a pas été confirmé.

## Automatisation FPKG

Le script `scripts/build-fpkg.ps1` automatise la préparation du titre PS5, puis peut appeler un outil FPKG déjà installé localement. Il ne contient aucun SDK, aucune clé Sony et ne fabrique pas de signature sans l’outil autorisé fourni par l’utilisateur.

L’archive de release contient également `templates/sce_sys/param.json`. Il s’agit d’un modèle public de métadonnées, pas d’un FPKG et pas d’un fichier extrait d’un jeu. Le `param.json` final doit être généré dans le dossier de travail par l’outil de préparation.

Préparation uniquement :

```powershell
.\scripts\build-fpkg.ps1 `
  -Pkg C:\PS3toPS5\input\Driver.pkg `
  -Rap C:\PS3toPS5\input\Driver.rap `
  -Firmware C:\PS3toPS5\input\PS3UPDAT.PUP
```

Avec un outil FPKG local, fournir ses arguments sous forme d’éléments séparés. Les variables `{TITLE}` et `{OUTPUT}` sont remplacées automatiquement :

```powershell
.\scripts\build-fpkg.ps1 `
  -Pkg C:\PS3toPS5\input\Driver.pkg `
  -Rap C:\PS3toPS5\input\Driver.rap `
  -Firmware C:\PS3toPS5\input\PS3UPDAT.PUP `
  -FpkgTool C:\chemin\vers\outil-fpkg.exe `
  -FpkgArguments @('--input','{TITLE}','--output','{OUTPUT}')
```

Ajouter `-Send` pour transmettre le FPKG déjà créé à PS5Upload. La syntaxe exacte de `-FpkgArguments` dépend de l’outil FPKG installé ; elle n’est volontairement pas inventée par le dépôt.

## Compilation (EXE autonome)

```powershell
python -m pip install -r requirements.txt
.\build.ps1        # produit dist\driver-ps5-auto-builder.exe (PyInstaller, one-file)
```

- `keys/pkgkeys.json` et toute autre clé de licence ou de paquet : fichier propre à chaque utilisateur et exclu du dépôt.

## Licences et dépendances tierces

- Le code de ce dépôt est sous licence MIT (`LICENSE`).
- Recompiler Studio est un logiciel tiers séparé, distribué par son auteur sous les conditions indiquées par son dépôt/source. Le builder peut récupérer ses sources à l'exécution ; aucun binaire du Studio n'est publié ici.
- `scetool`, `makeps3iso` et PS5Upload sont des outils tiers : téléchargez-les depuis leurs sources officielles et respectez leurs licences.
- Ce dépôt n'inclut ni logiciel propriétaire, ni jeu, ni firmware, ni licence, ni clé.

## Réglages conservés (settings/driver-san-francisco.json)

- Profil **PS5 base**, Vulkan, PPU LLVM par défaut, SPU « Background » (`spu-async.enable`).
- Sortie vidéo : depuis le param.json ; pas de framegen ; pas d'isolation SPU.
- PPSA auto-assigné (UP0000-PPSA95987_00-RPCS3RECOMPILER0 pour ce build).
- FPKG : compression « équilibré », sortie `D:/`.

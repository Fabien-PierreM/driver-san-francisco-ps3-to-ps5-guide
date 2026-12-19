# Tutoriel — préparer **Driver: San Francisco** PS3 pour PS5

## Version concernée

Réglages du profil utilisés pour *Driver: San Francisco*, édition **NPEB00632, version 01.00**. Ce dépôt ne contient pas le PKG, le RAP, l'ISO, le FPKG ni aucune clé. Chaque utilisateur fournit ses propres fichiers et outils.

## Résultat des essais sur la configuration de l'auteur

La préparation locale a reconnu `DRIVER San Francisco · NPEB00632 · 01.00`. Le paquet a été envoyé vers une PS5 de test et l'interface a atteint 100 %, mais le lancement jusqu'au menu principal n'a pas été vérifié. **La compatibilité complète n'est donc pas confirmée et le jeu n'est pas déclaré pleinement fonctionnel.** Toute reproduction doit être testée sur la propre configuration de l'utilisateur.

> Outils tiers non officiels. Respectez les lois locales et n'utilisez que du contenu et des licences que vous possédez ou êtes autorisé à utiliser.

| Élément | Valeur obligatoire |
|---|---|
| Jeu | **Driver: San Francisco** |
| Identifiant PS3 | **NPEB00632** |
| Content-ID | **EP0001-NPEB00632_00-DRIVERSFPS3PKG01** |
| Version | **01.00** |
| Identifiant PS5 généré lors du test | **PPSA95987** |
| Firmware PS3 utilisé par Recompiler Studio | **4.93** |

Un autre identifiant, une autre région ou une autre version peut nécessiter un autre profil. Ne poursuivez pas si le `TITLE_ID` ou le `CONTENT_ID` ne correspondent pas exactement.

> Le résultat n'est pas une conversion commerciale officielle de Sony : le moteur prépare un titre PS5 homebrew qui embarque le runtime de recompilation PS3. Il ne décompile pas le jeu en véritable portage natif.

---

## 1. Conditions légales et précautions

- Utilisez uniquement votre propre PKG, votre propre RAP et une console qui vous appartient.
- Ne distribuez pas le PKG, le RAP, les clés, les licences, le FPKG ou les fichiers extraits.
- Ne publiez pas votre `act.dat`, votre `idps` ou des identifiants de console.
- Faites une sauvegarde des données importantes de la PS5 avant toute installation.
- Ce tutoriel ne décrit pas l'installation d'un exploit ou le contournement de la sécurité de la console. La PS5 doit déjà être dans un environnement homebrew compatible.
- Travaillez hors ligne pendant la préparation et évitez d'utiliser votre compte PSN sur une console modifiée.

PS5Upload avertit lui-même que l'outil écrit sur le système de fichiers de la PS5, qu'une erreur peut laisser la base d'applications dans un état incohérent et que l'utilisation doit rester limitée à du contenu légalement détenu.

---

## 2. Matériel et logiciels nécessaires

### Sur le PC Windows

- Windows x64.
- Au moins **60 Go libres**, idéalement sur le disque de travail.
- `uv` ou Python 3.13+.
- Recompiler Studio v1.0 pour Windows x64.
- `scetool.exe` provenant de TrueAncestor SELF Resigner.
- `makeps3iso.exe` si vous voulez également générer l'ISO PS3.
- PS5Upload Desktop.
- Le projet `driver-ps5-auto-builder` fourni avec ce tutoriel.

### Fichiers personnels à fournir

1. Votre PKG PS3 de Driver correspondant exactement à `EP0001-NPEB00632_00-DRIVERSFPS3PKG01`.
2. Votre RAP correspondant exactement à ce même Content-ID.
3. Le firmware officiel `PS3UPDAT.PUP` 4.93.

Sony publie officiellement la mise à jour PS3 4.93 et indique de l'enregistrer sous le nom `PS3UPDAT.PUP`. Utilisez uniquement le fichier provenant de la page officielle Sony.

### Sur la PS5

- PS5 compatible avec votre environnement homebrew.
- PS5Upload déjà fonctionnel et capable de détecter la console.
- Espace libre suffisant pour le FPKG et son installation.
- Console et PC sur le même réseau local.

PS5Upload expose son moteur local sur `http://127.0.0.1:19113` et son serveur MCP sur `http://127.0.0.1:19113/mcp`, mais l'application doit être ouverte pour que le moteur réponde.

---

## 3. Organisation recommandée

Créez cette structure, avec vos propres chemins :

```text
C:\PS3toPS5\
├── driver-ps5-auto-builder\
├── tools\
│   ├── scetool.exe
│   ├── makeps3iso.exe
│   └── NPUB00000\
├── input\
│   ├── Driver-San-Francisco.pkg
│   ├── EP0001-NPEB00632_00-DRIVERSFPS3PKG01.rap
│   └── PS3UPDAT.PUP
└── work\
```

Conservez toujours les fichiers originaux dans `input`. Le builder écrit dans `work` et ne doit pas écraser le PKG ni le RAP source.

---

## 4. Installer l'environnement Python

Ouvrez PowerShell dans `C:\PS3toPS5\driver-ps5-auto-builder` :

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
```

Si `uv` n'est pas installé, utilisez Python :

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 5. Adapter la configuration à votre ordinateur

Ouvrez :

```text
settings\driver-san-francisco.json
```

Modifiez uniquement les chemins de votre ordinateur :

```json
{
  "ps3": {
    "template_dump": "C:/PS3toPS5/tools/NPUB00000",
    "scetool": "C:/PS3toPS5/tools/TrueAncestor/tool/scetool.exe",
    "makeps3iso": "C:/PS3toPS5/tools/makeps3iso.exe",
    "klics_db": "C:/PS3toPS5/tools/TrueAncestor/tool/klics.txt"
  },
  "ps5": {
    "firmware": {
      "pup_local": "C:/PS3toPS5/input/PS3UPDAT.PUP"
    }
  },
  "ps5upload": {
    "installer": "C:/Users/VOTRE_NOM/AppData/Local/PS5Upload/ps5upload-desktop.exe"
  },
  "fpkg": {
    "dossier_sortie": "C:/PS3toPS5/work"
  }
}
```

Ne modifiez pas ces valeurs pour cette version :

```text
jeu.title_id       = NPEB00632
jeu.content_id     = EP0001-NPEB00632_00-DRIVERSFPS3PKG01
ps5.options.display = Dal param.json
ps5.options.spu_mode = Background
ps5.flags.inplace  = true
```

---

## 6. Vérifier les fichiers avant de commencer

### Vérifier le Content-ID du PKG

Dans PowerShell :

```powershell
$pkg = 'C:\PS3toPS5\input\Driver-San-Francisco.pkg'
$bytes = [IO.File]::ReadAllBytes($pkg)
[Text.Encoding]::ASCII.GetString($bytes[48..83]).Trim([char]0)
```

La sortie attendue doit être :

```text
EP0001-NPEB00632_00-DRIVERSFPS3PKG01
```

### Vérifier le RAP

Le RAP doit faire **16 octets** et porter le même identifiant dans son nom :

```powershell
(Get-Item 'C:\PS3toPS5\input\EP0001-NPEB00632_00-DRIVERSFPS3PKG01.rap').Length
```

Résultat attendu :

```text
16
```

### Vérifier le firmware

Pour cette procédure, le fichier testé était :

```text
Taille : 206197916 octets
MD5   : a2b60b6ac1d2e49e230144345616927c
```

Le builder arrête automatiquement la procédure si la taille ou le MD5 ne correspondent pas.

---

## 7. Lancer la préparation automatique

Placez-vous dans le dossier du projet :

```powershell
Set-Location C:\PS3toPS5\driver-ps5-auto-builder
```

Lancez d'abord la préparation sans installation automatique sur la PS5 :

```powershell
.venv\Scripts\python.exe src\main.py `
  --settings settings\driver-san-francisco.json `
  --pkg 'C:\PS3toPS5\input\Driver-San-Francisco.pkg' `
  --rap 'C:\PS3toPS5\input\EP0001-NPEB00632_00-DRIVERSFPS3PKG01.rap' `
  --work 'C:\PS3toPS5\work' `
  --iso `
  --ps5-title-only
```

La chaîne effectue :

1. Vérification du `PS3UPDAT.PUP`.
2. Lecture du Content-ID.
3. Extraction du PKG vers un dump PS3.
4. Re-signature des SELF nécessaires.
5. Conversion de `PARAM.SFO` pour le mode disque dur.
6. Génération facultative de l'ISO PS3.
7. Préparation du titre PS5 par Recompiler Studio.
8. Création des métadonnées PS5 et du titre `PPSA95987`.

Le dossier de travail ne doit pas être vide au début. Le résultat principal se trouve normalement dans :

```text
C:\PS3toPS5\work\AutoBuilder-Dump\
```

Ne supprimez pas ce dossier avant d'avoir validé le lancement du jeu.

---

## 8. Préparation avec Recompiler Studio — méthode graphique recommandée

La fonction headless est fournie dans le projet, mais la méthode graphique est préférable pour une première installation, car elle affiche immédiatement les erreurs.

1. Ouvrez `Recompiler-Studio.exe`.
2. Sélectionnez le dossier `AutoBuilder-Dump` ou le dump PS3 produit à l'étape précédente.
3. Vérifiez que le logiciel affiche :
   - `DRIVER San Francisco` ;
   - `NPEB00632` ;
   - version `01.00`.
4. Sélectionnez le firmware local `PS3UPDAT.PUP` si Studio le demande.
5. Choisissez le profil **PS5 base**.
6. Gardez les réglages suivants :
   - affichage : depuis `param.json` ;
   - SPU : `Background` ;
   - PPU LLVM par défaut ;
   - frame generation : désactivée ;
   - isolation SPU : désactivée ;
   - compression : **Équilibrée**.
7. Cliquez sur **Préparer le jeu**.
8. Attendez la fin complète du traitement avant de fermer l'application.

Lors du premier lancement, Studio peut extraire et mettre en cache `dev_flash`. Cette phase peut être longue. Ne relancez pas plusieurs préparations en parallèle.

---

## 9. Créer le FPKG avec PS5Upload

1. Lancez PS5Upload Desktop.
2. Vérifiez que la PS5 apparaît comme connectée.
3. Ouvrez l'atelier de création de paquet.
4. Sélectionnez le titre préparé par Recompiler Studio.
5. Choisissez :
   - type : **FPKG / faux paquet `.pkg`** ;
   - compression : **Équilibrée** ;
   - sortie : `C:\PS3toPS5\work`.
6. Lancez la conversion.
7. Attendez l'apparition d'un fichier ressemblant à :

```text
UP0000-PPSA95987_00-RPCS3RECOMPILER0.pkg
```

Le nom peut varier si la version de Studio attribue un autre identifiant, mais le jeu reconnu doit rester `DRIVER San Francisco`.

---

## 10. Envoyer et installer sur la PS5

Depuis PS5Upload :

1. Sélectionnez le FPKG produit.
2. Choisissez la PS5 détectée.
3. Lancez l'envoi.
4. Lancez ensuite **Install**.
5. Attendez la fin du transfert et de l'installation.

L'écran peut rester plusieurs minutes sur `INSTALLATION` ou `Compiling PPU Modules`. Ne tuez pas le processus uniquement parce que le pourcentage semble immobile. Surveillez plutôt :

- l'activité réseau ;
- l'espace libre de la PS5 ;
- les journaux PS5Upload ;
- le changement d'état de la console.

Le serveur MCP de PS5Upload n'est disponible que lorsque son moteur tourne. Il peut être utilisé pour automatiser l'envoi, mais pour une première installation la GUI est recommandée. L'API et les noms d'outils peuvent changer entre versions ; la liste courante doit être découverte avec `tools/list`.

---

## 11. Validation finale

La conversion n'est considérée comme réussie que si toutes les étapes suivantes sont validées :

- le FPKG existe sur le PC ;
- l'installation PS5 se termine sans erreur ;
- `DRIVER San Francisco` apparaît dans le menu ;
- le jeu atteint son menu principal ;
- une nouvelle partie peut être lancée ;
- une sauvegarde de test peut être créée ;
- le PKG et le RAP originaux sont toujours présents dans `input`.

Ne concluez pas à la réussite simplement parce que PS5Upload affiche `100 %` : vérifiez réellement le lancement et le menu du jeu.

---

## 12. Dépannage

### `Content-ID différent`

Arrêtez la procédure. Vous n'avez pas la version configurée par ce tutoriel. Il faut un profil adapté à votre région/version.

### `RAP incorrect` ou licence absente

Le RAP ne correspond pas au Content-ID du PKG. N'utilisez pas le RAP d'une autre édition.

### `PS3UPDAT.PUP : empreinte inattendue`

Supprimez uniquement la copie de travail du firmware, retéléchargez le fichier depuis Sony et vérifiez le nom `PS3UPDAT.PUP`.

### `Error Input Path Folder!`

Le programme attend un **dossier de dump**, pas un fichier ISO, pour l'étape Recompiler Studio. Sélectionnez `AutoBuilder-Dump`.

### Recompiler Studio ne reconnaît pas le jeu

Vérifiez que le dossier contient notamment :

```text
PS3_GAME\PARAM.SFO
PS3_GAME\USRDIR\EBOOT.BIN
PS3_GAME\USRDIR\game.self
```

### PS5Upload ne voit pas la console

- Ouvrez PS5Upload avant de lancer l'automatisation.
- Vérifiez que le PC et la PS5 sont sur le même réseau.
- Vérifiez que l'environnement homebrew de la PS5 est déjà actif.
- Consultez le statut de la console dans PS5Upload avant l'envoi.

### Installation bloquée

Attendez plusieurs minutes et vérifiez les journaux. Si aucune activité n'apparaît, annulez proprement depuis PS5Upload, redémarrez la console et recommencez avec un FPKG conservé sur le PC. Ne relancez pas plusieurs installations simultanément.

### Échec après une mise à jour de PS5Upload

Les routes API/MCP peuvent changer d'une version à l'autre. Utilisez d'abord la GUI ; si vous utilisez le client MCP, relancez `tools/list` et ne supposez pas que les noms d'outils précédents sont encore valables.

---

## 13. Ce qu'il ne faut pas partager

Pour aider quelqu'un, partagez uniquement :

- ce tutoriel ;
- le code source du builder ;
- les fichiers de configuration génériques ;
- les liens vers les projets officiels.

Ne partagez pas :

- votre PKG ;
- votre RAP ;
- un FPKG contenant le jeu ;
- `act.dat`, `idps` ou clés de console ;
- une archive contenant des licences ou des clés privées.

Chaque utilisateur doit fournir ses propres fichiers et vérifier qu'il possède légalement cette édition précise.

---

## Résultat attendu

Avec les bons fichiers personnels et **exactement** la version `NPEB00632 / 01.00`, le résultat attendu est un paquet PS5 identifié comme `DRIVER San Francisco`, préparé avec le profil PS5 base, SPU Background, affichage depuis `param.json` et compression équilibrée.

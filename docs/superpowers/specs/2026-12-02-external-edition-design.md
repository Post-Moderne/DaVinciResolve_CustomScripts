# Édition externe de la PM-Suite Resolve — design court

## Intention
Envoyer à une personne extérieure au studio une version allégée de la PM-Suite (v1.9.0) : 4 modules, sans mise à jour automatique.

## Objectifs
- Modules gardés : Find & Replace, Timecode Extractor, BinBuilder, Markers → Stills.
- Aucune mise à jour : pas de bouton « Mises à jour… », pas de `pm_update.py`, pas d'accès GitHub dans l'installeur.
- Livrable : dossier + zip `dist/PM-Suite-External-<version>` prêt à envoyer, installable par double-clic (hors réseau), avec un `READ-ME.txt` bilingue FR/EN.
- Cohabitation : peut être installée à côté de la suite complète sans l'écraser.
- Régénérable à chaque nouvelle version de la suite.

## Non-objectifs / anti-objectifs
- Ne pas modifier la suite principale (pas de drapeau « édition » dans le code interne).
- Ne pas exposer CSV → Start TC, CSV → VFX ID (menu), SnapDrive Loader, ni leurs tests/fixtures.

## Approches
- **A. Script de build (retenu)** : `build_external.py` (Python, stdlib) génère un dossier propre depuis la source. Une seule source de vérité.
- B. Copie manuelle : diverge à la version suivante.
- C. Mode « externe » dans le code principal : le code interne (mise à jour, outils internes) resterait livré ; risque d'exposition.

## Décisions
- Le script copie `scripts/` vers un dossier de sortie, puis retire `pm_update.py`, `csv_to_tc.py`, `snapdrive*.py`, et réécrit le lanceur (liste `TOOLS` réduite aux 4 outils, bouton « Mises à jour… » et `_open_updater` supprimés).
- **Renommage pour la cohabitation** : les deux éditions partagent les dossiers Resolve (Utility et Modules). L'édition externe porte donc ses propres noms : menu `PM-Suite-External`, fenêtre « PM Suite External », modules `pm_common_ext.py` / `pm_tools_ext/`, fichier `VERSION-External`, installeur `Install-PM-Suite-External.command`. Les logs (`~/Logs/PM-Suite/`) et le choix de langue restent communs.
- `csv_to_vfxid.py` est conservé comme dépendance (Markers → Stills importe `tc_to_frames`), absent du menu.
- L'installeur externe est dérivé de `Install-PM-Suite.command` : mode local uniquement, plus de `ZIP_URL`/`curl`, plus de `pm_update.py` dans la liste de vérification ni la copie.
- Numéro de version identique à la suite (lu depuis `scripts/VERSION`) ; sélecteur FR/EN conservé.
- Les modifications de `PM-Suite.py` et de l'installeur se font par remplacements de texte exacts qui échouent si le motif n'est plus trouvé (pas de dérive silencieuse).

## Vérification
- Contrôle automatique dans le script : aucune occurrence de `pm_update`, `github`, `snapdrive`, `csv_to_tc`, « mises à jour » dans le lanceur et l'installeur ; aucun nom hérité de la suite complète (`pm_common`, `pm_tools`, `PM-Suite.py`, `VERSION`) ; import Python des 4 modules ; syntaxe de l'installeur (`bash -n`).
- Le script se lance hors du sandbox de l'outil (l'import teste le dossier Resolve App Store).
- Validation finale dans Resolve par l'utilisateur.

## Laissé au builder
Rien : dossier/zip de sortie et README sont fixés (voir Objectifs).

## Points à valider par l'utilisateur
- Test dans Resolve, y compris installation à côté de la suite complète (deux entrées dans Utility).
- `LICENSE.txt` (usage interne) non inclus dans le paquet externe.

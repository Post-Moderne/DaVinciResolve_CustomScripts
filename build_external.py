#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère l'édition externe de la PM Suite : 4 outils, sans mise à jour ni accès GitHub.
Elle s'installe sous le nom « PM-Suite-External » (menu, modules pm_common_ext / pm_tools_ext,
VERSION-External) pour cohabiter avec la suite complète dans les mêmes dossiers Resolve.

Usage : python3 build_external.py            → dist/PM-Suite-External-<version>/ et .zip
La suite principale n'est jamais modifiée : tout est copié puis retouché dans dist/.
Chaque retouche de texte échoue si son motif n'est plus trouvé (pas de dérive silencieuse).
"""
import os
import re
import shutil
import stat
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(ROOT, "scripts")

# Modules retirés du paquet (fichiers) et du menu (entrées de TOOLS).
# csv_to_vfxid.py reste livré : markers_to_stills en importe tc_to_frames. Il n'est plus dans le menu.
REMOVED_FILES = ["pm_update.py", "pm_tools/csv_to_tc.py", "pm_tools/snapdrive.py",
                 "pm_tools/snapdrive_analysis.py", "pm_tools/snapdrive_import.py",
                 "pm_tools/snapdrive_loader.py"]
REMOVED_MENU = ["pm_tools.csv_to_tc", "pm_tools.csv_to_vfxid", "pm_tools.snapdrive_loader"]
KEPT_MODULES = ["find_replace", "dji_tc", "bin_builder", "markers_to_stills"]

README = """PM Suite External — v{version}
==============================

FRANÇAIS
--------
Édition réduite de la PM Suite pour DaVinci Resolve 18+ (macOS).
Outils inclus : Find & Replace, Timecode Extractor, BinBuilder, Markers → Stills.

Installation
  1. Clic droit sur « Install-PM-Suite-External.command » > Ouvrir (la première fois,
     Gatekeeper bloque le double-clic).
  2. Dans Resolve : Workspace > Scripts > Utility > PM-Suite-External (redémarre Resolve
     si l'entrée est absente).

Cette version ne se met pas à jour toute seule : pour une nouvelle version, réinstalle
le nouveau paquet reçu. En cas de problème, envoie le dernier fichier de
~/Logs/PM-Suite/install/.

ENGLISH
-------
Reduced edition of PM Suite for DaVinci Resolve 18+ (macOS).
Included tools: Find & Replace, Timecode Extractor, BinBuilder, Markers → Stills.

Installation
  1. Right-click "Install-PM-Suite-External.command" > Open (the first time, Gatekeeper
     blocks a double-click).
  2. In Resolve: Workspace > Scripts > Utility > PM-Suite-External (restart Resolve if the
     entry is missing).

This version does not update itself: to get a new version, reinstall the new package you
receive. If something goes wrong, send the latest file from ~/Logs/PM-Suite/install/.
"""


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def replace_once(text, old, new, label):
    if text.count(old) != 1:
        sys.exit(f"ERREUR build : motif introuvable ou multiple ({label})")
    return text.replace(old, new)


def patch_launcher(text):
    for mod in REMOVED_MENU:
        text, n = re.subn(r'^    \(".*", ".*", "' + re.escape(mod) + r'"\),\n', "", text, flags=re.M)
        if n != 1:
            sys.exit(f"ERREUR build : entrée de menu {mod} introuvable")
    text, n = re.subn(r'        tk\.Button\(footer, text=tr\("Mises à jour…"\).*?\n'
                      r'                  command=self\._open_updater\)\.pack\(side="left", padx=20\)\n',
                      "", text, flags=re.S)
    if n != 1:
        sys.exit("ERREUR build : bouton « Mises à jour… » introuvable")
    text, n = re.subn(r'    def _open_updater\(self\):\n        self\._launch_tool\("pm_update"\)\n\n', "", text)
    if n != 1:
        sys.exit("ERREUR build : _open_updater introuvable")
    return text


def patch_installer(text):
    text = replace_once(text, "#    sinon télécharge la dernière version depuis GitHub.\n",
                        "#    (édition externe : aucun téléchargement, aucune mise à jour automatique).\n", "en-tête")
    text = re.sub(r'REPO="[^\n]*"\nZIP_URL="[^\n]*"\n\n', "", text, count=1)
    text, n = re.subn(r'else\n  TMP="\$\(mktemp -d\)".*?\nfi\n', 'else\n  fail "dossier scripts introuvable à côté de l\'installeur"\nfi\n', text,
                      count=1, flags=re.S)
    if n != 1:
        sys.exit("ERREUR build : bloc de téléchargement introuvable")
    text = replace_once(text, "pm_common.py pm_update.py VERSION pm_tools/__init__.py",
                        "pm_common.py VERSION pm_tools/__init__.py", "liste de vérification")
    text = replace_once(text, '"$SRC/pm_common.py" "$SRC/pm_update.py" "$SRC/VERSION"',
                        '"$SRC/pm_common.py" "$SRC/VERSION"', "copie")
    return text


def rename_edition(out):
    """Donne à l'édition externe ses propres noms : elle peut ainsi coexister avec la suite complète."""
    sc = os.path.join(out, "scripts")
    pc = os.path.join(sc, "pm_common.py")
    write(pc, replace_once(read(pc), 'os.path.abspath(__file__)), "VERSION")',
                           'os.path.abspath(__file__)), "VERSION-External")', "get_version"))
    for d, _, files in os.walk(sc):
        for fn in files:
            if fn.endswith(".py"):
                path = os.path.join(d, fn)
                t = re.sub(r"\bpm_common\b", "pm_common_ext", read(path))
                t = re.sub(r"\bpm_tools\b", "pm_tools_ext", t)
                write(path, t.replace("PM-Suite.py", "PM-Suite-External.py"))
    os.rename(pc, os.path.join(sc, "pm_common_ext.py"))
    os.rename(os.path.join(sc, "pm_tools"), os.path.join(sc, "pm_tools_ext"))
    os.rename(os.path.join(sc, "VERSION"), os.path.join(sc, "VERSION-External"))
    os.rename(os.path.join(sc, "PM-Suite.py"), os.path.join(sc, "PM-Suite-External.py"))

    launcher = os.path.join(sc, "PM-Suite-External.py")
    t = read(launcher)
    t = replace_once(t, 'self.title("PM Suite")', 'self.title("PM Suite External")', "titre")
    t = replace_once(t, 'text="⬡  PM SUITE"', 'text="⬡  PM SUITE EXTERNAL"', "en-tête")
    t = t.replace('messagebox.showwarning("PM Suite"', 'messagebox.showwarning("PM Suite External"')
    t = t.replace('messagebox.showerror("PM Suite"', 'messagebox.showerror("PM Suite External"')
    write(launcher, t)

    inst = os.path.join(out, "Install-PM-Suite.command")
    t = read(inst)
    t = t.replace('"$SRC/VERSION"', '"$SRC/VERSION-External"')
    t = replace_once(t, "pm_common.py VERSION pm_tools/__init__.py", "pm_common.py VERSION-External pm_tools/__init__.py",
                     "liste de vérification")
    t = t.replace("PM-Suite.py", "PM-Suite-External.py").replace("pm_common.py", "pm_common_ext.py")
    t = replace_once(t, "Utility > PM-Suite (", "Utility > PM-Suite-External (", "message final")
    t = t.replace("pm_tools", "pm_tools_ext").replace("PM Suite", "PM Suite External")
    write(inst, t)
    os.rename(os.path.join(out, "Install-PM-Suite.command"), os.path.join(out, "Install-PM-Suite-External.command"))


def main():
    version = read(os.path.join(SRC, "VERSION")).strip()
    name = f"PM-Suite-External-{version}"
    out = os.path.join(ROOT, "dist", name)
    if os.path.isdir(out):
        shutil.rmtree(out)
    shutil.copytree(os.path.join(SRC), os.path.join(out, "scripts"),
                    ignore=shutil.ignore_patterns("__pycache__", ".DS_Store"))
    sc = os.path.join(out, "scripts")
    for rel in REMOVED_FILES:
        os.remove(os.path.join(sc, rel))

    launcher = os.path.join(sc, "PM-Suite.py")
    write(launcher, patch_launcher(read(launcher)))
    installer = os.path.join(out, "Install-PM-Suite.command")
    write(installer, patch_installer(read(os.path.join(ROOT, "Install-PM-Suite.command"))))
    os.chmod(installer, 0o755)
    write(os.path.join(out, "READ-ME.txt"), README.format(version=version))
    rename_edition(out)
    launcher = os.path.join(sc, "PM-Suite-External.py")
    installer = os.path.join(out, "Install-PM-Suite-External.command")

    # ── Contrôles ─────────────────────────────────────────────────────────────
    bad = ("pm_update", "snapdrive", "csv_to_tc", "github", "mises à jour")
    for path in (launcher, installer):
        low = read(path).lower()
        for word in bad:
            if word in low:
                sys.exit(f"ERREUR build : « {word} » subsiste dans {os.path.basename(path)}")
    for d, _, files in os.walk(out):                  # aucun nom partagé avec la suite complète
        for fn in files:
            if fn.endswith((".py", ".command")):
                if re.search(r"\bpm_common\b|\bpm_tools\b|PM-Suite\.py|\"?\$SRC/VERSION\"", read(os.path.join(d, fn))):
                    sys.exit(f"ERREUR build : nom non renommé dans {fn}")
    code = ("import sys; sys.path.insert(0, %r); import tkinter, pm_common_ext, " % sc
            + ", ".join("pm_tools_ext." + m for m in KEPT_MODULES) + "; print('imports OK')")
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ERREUR build : import des modules impossible\n" + r.stderr)
    r = subprocess.run(["bash", "-n", installer], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ERREUR build : installeur invalide\n" + r.stderr)
    for d, _, files in os.walk(sc):                   # l'import a pu créer des __pycache__
        if os.path.basename(d) == "__pycache__":
            shutil.rmtree(d, ignore_errors=True)

    # ── Zip (installeur exécutable conservé) ──────────────────────────────────
    zip_path = out + ".zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for d, _, files in os.walk(out):
            for fn in sorted(files):
                full = os.path.join(d, fn)
                info = zipfile.ZipInfo.from_file(full, os.path.join(name, os.path.relpath(full, out)))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (stat.S_IFREG | os.stat(full).st_mode) << 16
                with open(full, "rb") as f:
                    z.writestr(info, f.read())
    print(f"✓ {out}\n✓ {zip_path}")


if __name__ == "__main__":
    main()

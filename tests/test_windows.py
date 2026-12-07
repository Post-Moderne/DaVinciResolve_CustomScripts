#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Ouvre chaque fenêtre de la suite sans Resolve, en français et en anglais."""

import glob
import importlib
import os
import sys
import tempfile
import tkinter as tk
import unittest
from tkinter import messagebox
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
sys.path.insert(0, SCRIPTS)

import pm_common  # noqa: E402
import pm_update  # noqa: E402
from pm_tools import i18n  # noqa: E402
from pm_tools import bin_builder, markers_to_stills, snapdrive_loader  # noqa: E402

for _path in glob.glob(os.path.join(SCRIPTS, "pm_tools", "*.py")):
    importlib.import_module("pm_tools." + os.path.basename(_path)[:-3])

# Toute nouvelle fenêtre est prise en compte sans toucher à ce test.
WINDOWS = sorted(pm_common.PMWindow.__subclasses__(), key=lambda c: c.__name__)

NO_RESOLVE = "Resolve absent (test)"


class WindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.root = tk.Tk()
        except tk.TclError as e:
            raise unittest.SkipTest(f"Pas d'affichage : {e}")
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        # Rien ne doit lire ni écrire les réglages réels du poste.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for module, name in ((pm_common, "LOG_ROOT"), (i18n, "CONFIG_PATH"),
                             (markers_to_stills, "CONFIG_PATH"), (snapdrive_loader, "CONFIG_PATH")):
            self.patch(module, name, os.path.join(tmp.name, module.__name__))
        self.addCleanup(setattr, i18n, "_current", i18n.language())

        # Une boîte de dialogue bloquerait le test : on la remplace.
        self.errors = []
        self.patch(messagebox, "showerror", lambda title, message, **kw: self.errors.append(message))
        # Les erreurs des callbacks Tk sont sinon seulement affichées.
        self.callback_errors = []
        self.patch(self.root, "report_callback_exception",
                   lambda *exc: self.callback_errors.append(exc[1]))

    def patch(self, target, name, value):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def open_and_check(self, cls):
        window = cls(self.root)
        try:
            window.update()
            self.assertTrue(window.main.winfo_children(), "fenêtre vide")
        finally:
            window.destroy()
        self.assertEqual(self.callback_errors, [])
        # _init_resolve attrape tout : seule l'absence de Resolve est une erreur attendue.
        self.assertEqual([e for e in self.errors if e != NO_RESOLVE], [])

    def test_all_windows_are_found(self):
        self.assertGreaterEqual(len(WINDOWS), 8, [c.__name__ for c in WINDOWS])

    def test_every_window_opens_without_resolve(self):
        self.patch(pm_common, "get_resolve_objects", mock.Mock(side_effect=RuntimeError(NO_RESOLVE)))
        for code in i18n.LANGUAGES:
            for cls in WINDOWS:
                with self.subTest(window=cls.__name__, language=code):
                    i18n.set_language(code)
                    self.errors.clear()
                    self.callback_errors.clear()
                    self.open_and_check(cls)

    def test_bin_builder_full_content(self):
        """Sans Media Pool, BinBuilder n'affiche qu'un message : on lui en fournit un vide."""
        self.patch(pm_common, "get_resolve_objects", lambda: (object(), object(), object()))
        for code in i18n.LANGUAGES:
            with self.subTest(language=code):
                i18n.set_language(code)
                self.open_and_check(bin_builder.BinBuilderWindow)


if __name__ == "__main__":
    unittest.main()

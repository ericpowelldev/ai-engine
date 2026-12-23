"""Tests of the audit `real_places`: a test that touches the home folder, the engine's folder, the network, or a real agent is a finding, and one that keeps to its own folders, fakes, and machine is none."""

# IMPORTS ---------------------------------------------------------------- #

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import List

from baseline.features.modules.module_code import import_module_file

RULES_FOLDER = Path(__file__).resolve().parents[4] / "features" / "audits" / "rules"

real_places = import_module_file(RULES_FOLDER / "real_places.py")

# CONSTANTS ---------------------------------------------------------------- #

IMPORTS = "import os, shutil, socket, subprocess, urllib.request\nfrom pathlib import Path\nfrom urllib.request import urlopen\nfrom baseline.file_names import ENGINE_ROOT\n"

# HELPERS ---------------------------------------------------------------- #


def lines_of(code: str, name: str = "lib/__tests__/test_shop.py") -> List[int]:
    """Write a file of a made-up engine, for which `brandx` is the program of an agent, and give the line of each finding on it, counted from the end of its imports."""
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(IMPORTS + code + "\n", encoding="utf-8")
        return [finding.line - IMPORTS.count("\n") for finding in real_places.real_place_findings([folder / name], folder, folder, ["brandx"])]


# CORE - TESTS ---------------------------------------------------------------- #


class RealPlacesTest(unittest.TestCase):
    def test_the_home_folder_and_a_fixed_place_are_found(self) -> None:
        for code in ('(Path.home() / ".brandx").mkdir()', 'read(os.path.expanduser("~"))', 'os.path.exists(os.path.join(os.environ["HOME"], "x"))', 'Path("/tmp/shop.txt").write_text("x")'):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [1])

    def test_a_write_into_the_engines_own_folder_is_found(self) -> None:
        for code, line in (
            ('Path(ENGINE_ROOT, "x.txt").write_text("x")', 1),
            ('ROOT = Path(__file__).resolve().parents[2]\nCACHE = ROOT / "docs"\nCACHE.mkdir()', 3),
            ('shutil.copytree(fixture, os.path.join(ENGINE_ROOT, "modules", "x"))', 1),
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [line])

    def test_the_network_and_a_real_program_are_found(self) -> None:
        for code in (
            'urlopen("https://example.org")',
            'urllib.request.urlopen("https://example.org")',
            'socket.create_connection(("example.org", 80))',
            'subprocess.run(["git", "clone", "https://example.org/shop.git"])',
            'os.system("curl https://example.org")',
            'subprocess.run(["brandx", "--version"])',
            'shutil.which("brandx")',
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [1])

    def test_a_place_and_a_program_of_the_tests_own_are_no_finding(self) -> None:
        for code in (
            '(home / ".brandx").mkdir()',
            'mock.patch.dict(os.environ, {"HOME": temporary})\nprint(Path.home())',
            'shutil.copytree(Path(ENGINE_ROOT) / "templates", temporary)',
            'print((Path(ENGINE_ROOT) / "version.json").read_text())',
            'subprocess.run(["brandx", "-p"], env={"PATH": programs})',
            'shutil.which("brandx", path=programs)',
            'subprocess.run(["git", "clone", str(remote)])',
        ):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])

    def test_the_machine_itself_a_swapped_call_and_code_outside_the_tests_are_no_finding(self) -> None:
        for code in ('urlopen(f"http://127.0.0.1:{port}/x")', 'mock.patch("urllib.request.urlopen")\nurllib.request.urlopen("https://example.org")', "print(socket.gethostname())"):
            with self.subTest(code=code):
                self.assertEqual(lines_of(code), [])
        self.assertEqual(lines_of('urlopen("https://example.org")', name="lib/shop.py"), [])


if __name__ == "__main__":
    unittest.main()

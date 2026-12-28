"""One logout menu at a time: the lock is taken when the program starts. Never opens the menu itself."""

import ast
import os
import tempfile
import threading
import time
import types
import unittest
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "usr/share/archlinux-logout/archlinux-logout.py"


def functions(folder):
    """Return take_lock from the program, working in folder instead of /tmp (importing it would need a screen)."""
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    tree.body = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ("_menu_runs", "take_lock")]
    code = ast.unparse(tree).replace("/tmp/", folder + "/")
    space = {"fn": types.SimpleNamespace(os=os), "time": time}
    exec(compile(code, "lock", "exec"), space)
    return space["take_lock"]


class Lock(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.lock = Path(tmp.name, "archlinux-logout.lock")
        self.pid = Path(tmp.name, "archlinux-logout.pid")
        self.take = functions(tmp.name)

    def test_ten_at_once_give_one_menu(self):
        gate, won = threading.Barrier(10), []

        def start():
            gate.wait()
            won.append(self.take())

        threads = [threading.Thread(target=start) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(won.count(True), 1)

    def test_a_crashed_menu_does_not_block_the_next(self):
        self.lock.touch()
        self.assertFalse(self.take())  # just made: that menu is still starting
        os.utime(self.lock, (time.time() - 60,) * 2)
        self.pid.write_text("999999999")
        self.assertTrue(self.take())

    def test_an_open_menu_keeps_its_lock(self):
        self.lock.touch()
        os.utime(self.lock, (time.time() - 60,) * 2)
        import subprocess
        import sys
        menu = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "archlinux-logout"])
        self.addCleanup(menu.wait)
        self.addCleanup(menu.kill)
        self.pid.write_text(str(menu.pid))
        self.assertFalse(self.take())


if __name__ == "__main__":
    unittest.main()

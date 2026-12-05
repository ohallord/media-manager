import os
import stat
import subprocess
import tempfile
import unittest

INSTALL = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "install.sh"))


class TestInstallScriptDbPath(unittest.TestCase):
    """install.sh writes the watcher unit; MM_DB_PATH must reach it as DB_PATH."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mm_install_")
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        # sudo runs the command unprivileged; systemctl is a no-op.
        for name, body in (("sudo", 'exec "$@"\n'), ("systemctl", "exit 0\n")):
            path = os.path.join(self.bin, name)
            with open(path, "w") as fh:
                fh.write("#!/bin/sh\n" + body)
            os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
        self.unit = os.path.join(self.tmp, "watcher.service")
        self.envfile = os.path.join(self.tmp, "watcher.env")

    def _install(self, **extra):
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}",
               "MM_UNIT_FILE": self.unit, "MM_ENV_FILE": self.envfile}
        env.pop("MM_DB_PATH", None)
        env.update(extra)
        res = subprocess.run(["bash", INSTALL], env=env, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        with open(self.unit) as fh:
            return fh.read()

    def test_db_path_written_to_unit(self):
        unit = self._install(MM_DB_PATH="/srv/shared/media.db")
        self.assertIn("Environment=DB_PATH=/srv/shared/media.db\n", unit)

    def test_no_db_path_by_default(self):
        self.assertNotIn("DB_PATH", self._install())

    def test_relative_db_path_rejected(self):
        env = {**os.environ, "PATH": f"{self.bin}:{os.environ['PATH']}",
               "MM_UNIT_FILE": self.unit, "MM_ENV_FILE": self.envfile,
               "MM_DB_PATH": "rel/media.db"}
        res = subprocess.run(["bash", INSTALL], env=env, capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)
        self.assertFalse(os.path.exists(self.unit))


if __name__ == "__main__":
    unittest.main()

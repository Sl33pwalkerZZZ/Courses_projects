"""Small launcher-boundary regressions; no working database or network access."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from scripts.agent_demo.launch import REPO, configure


class DemoBoundaries(unittest.TestCase):
    def test_repository_root_rejected_before_django_setup(self):
        with self.assertRaisesRegex(RuntimeError, 'outside the repository'):
            configure(REPO)

    def test_nonempty_new_root_not_seeded(self):
        with tempfile.TemporaryDirectory() as directory:
            sentinel = Path(directory) / 'preserve.txt'
            sentinel.write_text('preserve')
            with self.assertRaisesRegex(RuntimeError, 'must be empty'):
                configure(directory)
            self.assertEqual(sentinel.read_text(), 'preserve')
            self.assertEqual(list(Path(directory).iterdir()), [sentinel])

    def test_shared_directory_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            os.chmod(directory, 0o755)
            with self.assertRaisesRegex(RuntimeError, 'mode 700'):
                configure(directory)
            self.assertFalse((Path(directory) / 'demo-config.json').exists())

    def test_external_connections_blocked_before_transport(self):
        result = subprocess.run([sys.executable, '-B', '-c',
            "from scripts.agent_demo.runtime import isolate_network; "
            "isolate_network(); import socket; socket.socket().connect(('192.0.2.1', 443))"],
            cwd=REPO, capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('forbids non-loopback connections', result.stderr)

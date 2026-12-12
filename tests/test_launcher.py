from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from windows_server import get_api_key

class LauncherTest(unittest.TestCase):
    def test_key_persists(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "local" / "key.txt"
            a = get_api_key(path)
            self.assertEqual(len(a), 64)
            self.assertEqual(a, get_api_key(path))
            self.assertEqual(path.read_text().strip(), a)

    def test_invalid_key_rejected(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "key.txt"
            path.write_text("bad")
            with self.assertRaises(RuntimeError):
                get_api_key(path)

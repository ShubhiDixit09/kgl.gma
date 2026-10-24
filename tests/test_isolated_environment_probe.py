import hashlib
from pathlib import Path
import tempfile
import unittest

from scripts.probe_isolated_test_environments import verify_bundle


class IsolatedEnvironmentProbeTests(unittest.TestCase):
    def test_frozen_identity_accepts_exact_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'group'; directory.mkdir()
            raw = b'known staged wheel bytes'
            (directory / 'package.whl').write_bytes(raw)
            groups = [{'group':'group','wheels':[{'filename':'package.whl',
                       'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}]}]
            verify_bundle(tmp, groups)
            # Same size is not enough: corrupted content must be rejected.
            (directory / 'package.whl').write_bytes(b'x' * len(raw))
            with self.assertRaises(ValueError):
                verify_bundle(tmp, groups)

    def test_extra_or_missing_wheels_rejected_before_installation(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / 'group'; directory.mkdir()
            groups = [{'group':'group','wheels':[{'filename':'package.whl',
                       'bytes':1,'sha256':hashlib.sha256(b'a').hexdigest()}]}]
            with self.assertRaises(ValueError):
                verify_bundle(tmp, groups)
            (directory / 'package.whl').write_bytes(b'a')
            (directory / 'unplanned.whl').write_bytes(b'b')
            with self.assertRaises(ValueError):
                verify_bundle(tmp, groups)


if __name__ == '__main__':
    unittest.main()

from pathlib import Path
import contextlib
import io
import runpy
import sys
import sysconfig
import unittest

root = Path(__file__).resolve().parents[1]
manager = runpy.run_path(str(root / "system/usr-local-sbin/bedrock-world-manager"))
runtime = manager["chunk_runtime"]
runtime.__globals__.update(ASSETS=root / "app/public/assets", LEGACY_PYTHON="/nonexistent/python")
wheel = (root / "app/public/assets" / manager["WHEEL"]).read_bytes()
assert manager["checked_wheel"](io.BytesIO(wheel)) == wheel
try:
    with contextlib.redirect_stdout(io.StringIO()):
        manager["checked_wheel"](io.BytesIO(wheel[:-1]))
except SystemExit:
    pass
else:
    raise AssertionError("Corrupt wheel accepted")
if sysconfig.get_config_var("SOABI") != "cpython-313-x86_64-linux-gnu":
    sys.exit("Run this integration test on Debian 13 amd64")
python, data = runtime()
assert python == "/usr/bin/python3" and data == wheel
manager["load_bundled"](io.BytesIO(data))
suite = runpy.run_path(str(root / "tests/test_chunks.py"))
result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(suite["Chunks"]))
if result.skipped or not result.wasSuccessful():
    sys.exit(1)

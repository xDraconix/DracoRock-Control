"""Exercise package removal without touching an installed Minecraft server."""
import contextlib
import io
import json
from pathlib import Path
import runpy
import tempfile
import uuid
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
module = runpy.run_path(str(root / "system/usr-local-sbin/bedrock-addon-manager"))
remove = module["remove_pack"]
scope = remove.__globals__

with tempfile.TemporaryDirectory() as temporary:
    base = Path(temporary)
    scope.update(BASE=base, stopped=lambda: None)
    world = base / "worlds/Test"
    world.mkdir(parents=True)
    (base / "server.properties").write_text("level-name=Test\n")
    uid = str(uuid.uuid4())
    folder = "panel-" + uid
    package = base / "behavior_packs" / folder
    package.mkdir(parents=True)
    manifest = {"header": {"uuid": uid, "version": [1, 0, 0], "name": "Test"},
                "modules": [{"type": "data"}]}
    (package / "manifest.json").write_text(json.dumps(manifest))
    assignments = world / "world_behavior_packs.json"
    assignments.write_text(json.dumps([{"pack_id": uid, "version": [1, 0, 0]}]))
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            remove("behavior", uid, folder)
        except SystemExit:
            pass
        else:
            raise AssertionError("Package used by a world was removed")
    assert package.exists()
    assignments.write_text("[]")
    real_path = Path
    def test_path(value):
        return real_path(base / "snapshots") if value == "/var/backups/bedrock-control-pro" else real_path(value)
    with patch.object(scope["pathlib"], "Path", side_effect=test_path):
        with contextlib.redirect_stdout(io.StringIO()):
            remove("behavior", uid, folder)
    assert not package.exists()
    assert list((base / "snapshots").glob("addon-remove-*/package.tar.gz"))
    assert assignments.read_text() == "[]"
print("OK: used packages protected, unused package removed with recovery archive")

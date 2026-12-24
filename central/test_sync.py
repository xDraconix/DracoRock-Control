"""Run as root in CI. All paths point to temporary fixtures."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sync as agent


class Sync(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        for key in ('SOURCE','TARGET','CONFIG'):
            path=root/key
            path.mkdir(mode=0o700)
            change=patch.object(agent,key,path)
            change.start()
            self.addCleanup(change.stop)
        link=patch.object(agent,'reload_link')
        self.restart=link.start()
        self.addCleanup(link.stop)
        for name in ('client.crt','client.key','ca.crt','host'):
            (agent.CONFIG/name).write_text('unchanged')
        for name in agent.SCRIPTS:
            (agent.SOURCE/name).write_text('value=1')
            (agent.TARGET/name).write_text('value=1')
        (agent.SOURCE/'AGENT_VERSION').write_text('3.9.2\n')
        (agent.TARGET/'collect.py').write_text('value=0')

    def test_existing(self):
        self.assertTrue(agent.sync())
        self.assertFalse(agent.sync())
        self.restart.assert_not_called()
        self.assertEqual((agent.TARGET/'collect.py').read_text(),'value=1')
        self.assertEqual((agent.TARGET/'.previous/collect.py').read_text(),'value=0')
        for f in agent.CONFIG.iterdir():
            self.assertEqual(f.read_text(),'unchanged')

    def test_unpaired(self):
        (agent.CONFIG/'client.crt').unlink()
        self.assertFalse(agent.sync())
        self.assertFalse((agent.TARGET/'AGENT_VERSION').exists())
        self.assertEqual((agent.TARGET/'collect.py').read_text(),'value=0')

    def test_legacy(self):
        (agent.CONFIG/'host').unlink()
        (agent.TARGET/'link.py').write_text('legacy=True')
        self.assertTrue(agent.sync())
        self.assertEqual((agent.TARGET/'link.py').read_text(),'legacy=True')
        self.restart.assert_not_called()

    def test_symlink(self):
        f=agent.TARGET/'worker.py'
        f.unlink()
        f.symlink_to(agent.CONFIG/'client.key')
        with self.assertRaises(RuntimeError):agent.sync()
        self.assertEqual((agent.CONFIG/'client.key').read_text(),'unchanged')

    def test_syntax(self):
        (agent.SOURCE/'link.py').write_text('invalid code!')
        with self.assertRaises(SyntaxError):agent.sync()
        self.assertEqual((agent.TARGET/'collect.py').read_text(),'value=0')

    def test_restore(self):
        (agent.SOURCE/'link.py').write_text('value=2')
        self.restart.side_effect=[RuntimeError('test'),None]
        with self.assertRaises(RuntimeError):agent.sync()
        self.assertEqual((agent.TARGET/'link.py').read_text(),'value=1')
        self.assertEqual((agent.TARGET/'collect.py').read_text(),'value=0')
        self.assertFalse((agent.TARGET/'AGENT_VERSION').exists())
        self.assertEqual(self.restart.call_count,2)

if __name__=='__main__':unittest.main()

import unittest
from unittest.mock import patch
from types import SimpleNamespace
import worker as w

class Controls(unittest.TestCase):
    def setUp(self):
        runner=patch.object(w.subprocess,'run',return_value=SimpleNamespace(stdout='inactive'))
        self.runner=runner.start()
        self.addCleanup(runner.stop)
        helper=patch.object(w,'call',return_value={'targets':['Copy']})
        self.call=helper.start()
        self.addCleanup(helper.stop)

    def test_service(self):
        for op in ('start','stop','restart','backup'):
            w.dispatch(dict(op=op,confirm=op))
            self.call.assert_called_with(w.CONTROL,op)

    def test_console(self):
        for op in ('minecraft','say'):
            w.dispatch(dict(op=op,name='list'))
            self.call.assert_called_with(w.CONSOLE,'send',op,'list')

    def test_worlds(self):
        w.dispatch(dict(op='rename',name='Test',target='Copy'))
        self.call.assert_called_with(w.WORLD,'rename','Test','Copy')
        w.dispatch(dict(op='delete',name='Copy',confirm='Copy'))
        self.call.assert_called_with(w.WORLD,'delete','Copy','Copy')
        w.dispatch(dict(op='restore',id='a'*64,target='Copy',confirm='Copy'))
        self.assertEqual(self.call.call_args.args,(w.CONTROL,'restore-world'))

    def test_active(self):
        self.runner.return_value.stdout='active'
        for op in ('create','rename','delete','select','world-backup','restore','chunks'):
            with self.assertRaisesRegex(ValueError,'stoppen'):
                w.dispatch(dict(op=op,name='Test',target='Copy',confirm='Test'))
        self.call.assert_not_called()

    def test_reject(self):
        for data in [dict(op='stop'),dict(op='delete',name='A',confirm='B'),
                     dict(op='say',name='a\nb'),dict(op='unknown'),dict(op='download',id='../a')]:
            with self.assertRaises(ValueError):
                w.dispatch(data)
        self.call.assert_not_called()

if __name__=='__main__':
    unittest.main()

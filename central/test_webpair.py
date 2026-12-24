import base64, json, ssl, tempfile, unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
import webpair as w


class WebPair(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        raw=bytes([192,168,0,1])+bytes(range(16))+b'test'
        # Match the minimum input size with a longer dummy CA.
        self.token='DR1.'+base64.urlsafe_b64encode(raw+b'z'*80).decode().rstrip('=')
        self.ca=ssl.DER_cert_to_PEM_cert(b'test'+b'z'*80)
        (self.root/'client.csr').write_text('request')
        self.conn=MagicMock()
        self.conn.getresponse.return_value.status=200
        for mock in [patch.object(w,'BASE',self.root),patch.object(w,'AGENT',self.root),
                     patch.object(w.ssl,'create_default_context'),
                     patch.object(w.http.client,'HTTPSConnection',return_value=self.conn)]:
            mock.start()
            self.addCleanup(mock.stop)

    def test_existing(self):
        (self.root/'client.crt').write_text('original')
        (self.root/'ca.crt').write_text(self.ca)
        self.conn.getresponse.return_value.read.return_value=b'{"probe":true}'
        with patch.object(w,'install') as install:
            w.pair(self.token)
            install.assert_not_called()
        self.assertEqual((self.root/'client.crt').read_text(),'original')

    def test_new(self):
        self.conn.getresponse.return_value.read.return_value=b'{"cert":"signed"}'
        with patch.object(w,'install') as install:
            w.pair(self.token)
            self.assertEqual([x.args[0] for x in install.call_args_list],['prepare','enable'])
            self.assertEqual(install.call_args.args[-1],'192.168.0.1')
        self.assertEqual(json.loads(self.conn.request.call_args.args[2])['csr'],'request')
        self.assertEqual((self.root/'client.crt').read_text(),'signed')

    def test_invalid(self):
        for token in ['bad','DR1.'+'A'*140,'DR1.'+'_'*120]:
            with self.assertRaises(ValueError):w.pair(token)
        self.conn.connect.assert_not_called()

    def test_rejected(self):
        self.conn.getresponse.return_value.status=403
        with patch.object(w,'install') as install:
            with self.assertRaises(ValueError):w.pair(self.token)
            self.assertEqual(install.call_count,1)
            self.assertFalse((self.root/'client.crt').exists())

if __name__=='__main__':unittest.main()

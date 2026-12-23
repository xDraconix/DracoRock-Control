import pathlib, runpy, struct, tempfile, unittest, contextlib, io
from unittest.mock import patch
try:
    from leveldb import LevelDB
except ImportError:
    LevelDB=None

m=runpy.run_path(str(pathlib.Path(__file__).resolve().parents[1]/'system/usr-local-sbin/bedrock-world-manager'))
pack=lambda *n:struct.pack('<'+'i'*len(n),*n)

class Chunks(unittest.TestCase):
    def test_rename(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root=pathlib.Path(tmp)
            worlds=root/'worlds'
            props=root/'server.properties'
            props.write_bytes(b'# keep\r\nlevel-name=Test\r\nseed=5\r\n')
            for name in ['Test','Other']:
                path=worlds/name
                path.mkdir(parents=True)
                (path/'level.dat').write_bytes(b'original')
            rename=m['rename_world']
            with patch.dict(rename.__globals__,BASE=root,WORLDS=worlds,PROPS=props,offline=lambda:None):
                for invalid in ['../bad','', 'Other','other','.hidden','bad\nname']:
                    with self.assertRaises(SystemExit):
                        rename('Test',invalid)
                with patch('os.replace',side_effect=OSError),self.assertRaises(SystemExit):
                    rename('Test','Rollback')
                self.assertTrue((worlds/'Test').exists())
                rename('Other','Backup world')
                self.assertEqual(m['current']()[0],'Test')
                rename('Test','Dörfchen')
                self.assertEqual(props.read_bytes(),'# keep\r\nlevel-name=Dörfchen\r\nseed=5\r\n'.encode())
                self.assertEqual((worlds/'Dörfchen/level.dat').read_bytes(),b'original')
                self.assertFalse((worlds/'Test').exists())

    def test_bounds(self):
        test=m['zone_test']
        self.assertTrue(test(-1,0,['square',0,0,1],True))
        self.assertFalse(test(-1,0,['square',0,0,1],False))
        self.assertFalse(test(-1,-1,['circle',0,0,1],True))
        self.assertTrue(test(-1,-1,['chunk',-16,-1,0],False))
        for dim in [True,-1,3]:
            with self.assertRaises(ValueError):
                m['parse_plan'](dict(dim=dim,mode='inside',zones=[['chunk',0,0,0]]))

    @unittest.skipUnless(LevelDB,'install amulet-leveldb')
    def test_unknown_record_aborts_before_deletion(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/'db'
            a,b=pack(0,0),pack(1,0)
            records={a+b',':b'v',b+b',':b'v',b+bytes([0x77]):b'structure',b+bytes([0xfe]):b'unknown'}
            db=LevelDB(str(path),True)
            for k,v in records.items():
                db[k]=v
            db.close()
            plan=dict(dim=0,mode='outside',zones=[['chunk',0,0,0]])
            plan['confirm']=m['prune'](path,plan,'test')['token']
            out=io.StringIO()
            with contextlib.redirect_stdout(out),self.assertRaises(SystemExit):
                m['prune'](path,plan,'test')
            self.assertIn('0xFE',out.getvalue())
            db=LevelDB(str(path))
            self.assertEqual(dict(db.iterate()),records)
            db.close()

    @unittest.skipUnless(LevelDB,'install amulet-leveldb')
    def test_world(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp)
            src=root/'worlds'/'Test'
            src.mkdir(parents=True)
            (src/'level.dat').write_bytes(b'test')
            a,b,c=pack(0,0),pack(-1,2),pack(-1,2,1)
            uid=b'12345678'
            shared=b'87654321'
            keep={a+b'\x77':b'protected',c+b'\x77':b'nether',a+b',':b'v',c+b',':b'v',b'digp'+c:shared,b'actorprefix'+shared:b'entity',b'~local_player':b'p'}
            records={**keep,b+b'\x77':b'structure',b+b',':b'v',b+b'/\xff':b'sub',b'digp'+b:uid+shared,b'actorprefix'+uid:b'e'}
            db=LevelDB(str(src/'db'),True)
            for k,v in records.items():
                db[k]=v
            db.close()
            before=m['fingerprint'](src)
            def run(**extra):
                out=io.StringIO()
                with contextlib.redirect_stdout(out):
                    m['chunk_copy'](dict(name='Test',mode='outside',zones=[['chunk',0,0,0]],dim=0,**extra))
                return m['json'].loads(out.getvalue())
            with patch.dict(m['chunk_copy'].__globals__,BASE=root,WORLDS=src.parent,PROPS=root/'server.properties',offline=lambda:None):
                plan=run()
                self.assertEqual(plan['count'],1)
                with self.assertRaises(SystemExit):
                    run(confirm='stale')
                with self.assertRaises(SystemExit):
                    run(confirm=plan['token'],target='Other')
                named=run(target='Test Copy')
                result=run(confirm=named['token'],target='Test Copy')
                self.assertEqual(result['target'],'Test Copy')
                auto=run(confirm=plan['token'])
                self.assertTrue(auto['target'].startswith('Chunks-'))
                self.assertEqual(m['fingerprint'](src),before)
                db=LevelDB(str(src.parent/result['target']/'db'))
                self.assertEqual(dict(db.iterate()),keep)
                db.close()

if __name__=='__main__':
    unittest.main()

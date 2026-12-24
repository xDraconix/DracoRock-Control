import contextlib, hashlib, io, json, pathlib, runpy, subprocess, tempfile, unittest, zipfile
from unittest.mock import patch

tools = pathlib.Path(__file__).resolve().parents[1]/'system/usr-local-sbin'
delete = runpy.run_path(str(tools/'bedrock-world-manager'))['delete_world']
world_zip = runpy.run_path(str(tools/'dracorock-backup-manager'))['world_zip']

class DeleteWorld(unittest.TestCase):
    def test_safeguards_and_verified_backup(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            root = pathlib.Path(tmp)
            worlds = root/'worlds'
            props = root/'server.properties'
            props.write_text('level-name=TestWorld\n')
            name = 'Test World'
            src = worlds/name
            for path in [src,worlds/'TestWorld']:
                (path/'db').mkdir(parents=True)
                (path/'level.dat').write_bytes(b'test')
                (path/'db/1.ldb').write_bytes(b'blocks')
            backups = root/'backups'
            folder = backups/hashlib.sha256(name.encode()).hexdigest()[:24]
            folder.mkdir(parents=True)
            with patch.dict(delete.__globals__,BASE=root,WORLDS=worlds,PROPS=props,
                            BACKUP_ROOT=backups,offline=lambda:None,is_running=lambda:False), \
                 patch.dict(world_zip.__globals__,offline=lambda:None), \
                 patch('subprocess.run') as job:
                for args in [('TestWorld','TestWorld'),(name,'TestWorld'),('../bad','../bad')]:
                    with self.assertRaises(SystemExit):
                        delete(*args)
                job.assert_not_called()
                job.return_value=subprocess.CompletedProcess([],1,b'{}')
                with self.assertRaises(SystemExit):
                    delete(name,name)
                bad=folder/'wrong.zip'
                with zipfile.ZipFile(bad,'w') as z:
                    z.writestr('level.dat',b'changed')
                def response(path):
                    return subprocess.CompletedProcess([],0,json.dumps(dict(ok=True,worlds=[str(path)])))
                job.return_value=response(bad)
                with self.assertRaises(SystemExit):
                    delete(name,name)
                self.assertTrue(src.exists())
                archive=world_zip(src,folder)
                job.return_value=response(archive)
                delete(name,name)
                self.assertFalse(src.exists())
                self.assertTrue((worlds/'TestWorld/level.dat').exists())
                with zipfile.ZipFile(archive) as z:
                    self.assertEqual(z.read('db/1.ldb'),b'blocks')
                self.assertEqual(props.read_text(),'level-name=TestWorld\n')

if __name__=='__main__':
    unittest.main()

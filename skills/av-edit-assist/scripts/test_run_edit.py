import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

MOCK = """
from pathlib import Path
import json,sys,os
mode = sys.argv[1]
p = Path(sys.argv[3])
assert p.is_absolute()
p.mkdir()
with open('events','a') as f: print(mode,file=f)
s = os.getenv('CASE','ok')
d = {'status':s}
if mode!='qc':
    c=p/'candidate.wav'
    c.write_bytes(b'stub')
    d['candidate']=str(c)
if s=='badpath':d.update(status='ok',candidate='/other.wav')
if s=='conflict':d.update(status='ok')
if s!='missing':(p/'report.json').write_text(json.dumps(d))
sys.exit(1 if s in ('review','conflict') else 0)
"""
RENDER = """
import os,sys,json
from pathlib import Path
with open('events','a') as f:print('render',file=f)
Path('seen').write_text(json.dumps([sys.argv[1:],os.getenv('EDIT_SYNC_WAV'),os.getenv('EDIT_MIX_WAV')]))
if not os.getenv('SKIP'):Path('new.mp4').write_bytes(b'new')
sys.exit(int(os.getenv('EXIT','0')))
"""
MIX = ['--voice','dry','--music','bgm','--offer-candidate']
SYNC = ['--reference','cam','--source','rec','--offer-candidate']


class Bridge(unittest.TestCase):
    def test_delivery_isolation(self):
        for checks in (None, 'delivery', 'delivery/sub/logs', 'alias/logs',
                       'alias', 'checks', 'safe'):
            with self.subTest(checks=checks), tempfile.TemporaryDirectory(
                    dir=os.environ.get('TEST_ROOT')) as folder:
                d = Path(folder)
                shutil.copy(Path(__file__).with_name('run_edit.py'), d)
                (d/'assist.py').write_text(MOCK)
                (d/'delivery/sub').mkdir(parents=True)
                (d/'alias').symlink_to('delivery/sub')
                if checks == 'checks':
                    (d/'checks').symlink_to('delivery')
                video = 'delivery/sub/视频.mp4' if checks else 'delivery/视频.mp4'
                opts = ['--checks', checks] if checks else []
                r = subprocess.run([sys.executable,'-IBS','run_edit.py','--video',video,
                                    *opts,*MIX,'--',sys.executable,'-IBS','-c',
                                    RENDER.replace('new.mp4',video)],cwd=d,capture_output=True)
                self.assertEqual(r.returncode,0,r.stderr)
                self.assertEqual(set((d/'delivery').rglob('*')), {d/'delivery/sub', d/video})
                allowed = checks in (None,'safe')
                self.assertEqual((d/'events').read_text().split(),
                                 ['mix','render','qc'] if allowed else ['render'])
                self.assertEqual(len(list(d.rglob('run.json'))), int(allowed))
                if not allowed:
                    self.assertIn('需补检',r.stderr.decode())

    def run_case(self, flags, expected, offer=0, old=False, **extra):
        with tempfile.TemporaryDirectory(dir=os.environ.get('TEST_ROOT')) as folder:
            d = Path(folder)
            shutil.copy(Path(__file__).with_name('run_edit.py'), d)
            if 'MISSING' not in extra:
                (d/'assist.py').write_text(MOCK)
            if old:
                (d/'new.mp4').write_bytes(b'new')
            (d/'blocked').write_text('file')
            args = ['a b', ';$x', '--off']
            r = subprocess.run([sys.executable,'-IBS','run_edit.py','--video','new.mp4',*flags,
                                '--',sys.executable,'-IBS','-c',RENDER,*args],cwd=d,
                               env=dict(os.environ,EDIT_SYNC_WAV='old',EDIT_MIX_WAV='old',**extra),
                               capture_output=True)
            self.assertEqual(r.returncode,int(extra.get('EXIT','0')),r.stderr)
            self.assertEqual((d/'events').read_text().split(),expected.split())
            seen = json.loads((d/'seen').read_text())
            self.assertEqual(seen[0],args)
            self.assertEqual([i for i in (1,2) if seen[i]], [offer] if offer else [])
            if offer:
                self.assertTrue(Path(seen[offer]).is_file())
            logs=list(d.glob('checks/*/run.json'))
            return json.loads(logs[0].read_text()) if logs else {}

    def test_default(self):
        self.assertEqual(self.run_case([], 'render qc')['qc']['status'],'ok')

    def test_failure(self):
        self.run_case([], 'render', EXIT='37')

    def test_off(self):
        self.assertFalse(self.run_case(MIX+SYNC+['--off'],'render'))
        self.run_case(MIX+['--no-mix'],'render qc')
        self.run_case(SYNC+['--no-sync'],'render qc')
        self.run_case(MIX+['--no-qc'],'mix render',2)

    def test_stale(self):
        for opt in ({'old':True},{'SKIP':'1'},{'SKIP':'1','old':True}):
            self.assertEqual(self.run_case([], 'render',**opt)['qc']['status'],'review')

    def test_audio(self):
        self.run_case(MIX,'mix render qc',2)
        self.run_case(SYNC,'sync render qc',1)
        self.run_case(SYNC+MIX,'sync render qc')
        self.run_case(MIX[:-1],'mix render qc')
        self.run_case(['--voice','dry'],'render qc')

    def test_fallback(self):
        for s in ['review','missing','unknown','conflict','badpath']:
            with self.subTest(case=s):
                self.assertNotEqual(self.run_case(MIX,'mix render qc',CASE=s)['mix']['status'],'ok')
        self.run_case(MIX+['--checks','blocked'],'render')
        self.assertEqual(self.run_case(MIX,'render',MISSING='1')['qc']['status'],'unavailable')


if __name__=='__main__':
    unittest.main()

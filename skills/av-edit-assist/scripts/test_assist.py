"""Run with python3 -IBS test_assist.py under a private TMPDIR."""
import array, json, os, random, subprocess, sys, tempfile, unittest, wave
from pathlib import Path

CORE=Path(__file__).resolve().with_name('assist.py')
FF=Path(os.environ.get("AV_FFMPEG_BIN", "/opt/av-tools/media")).resolve() / "ffmpeg"

class TestAssist(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.root=Path(cls.tmp.name)
        r=random.Random(17)
        def noise():
            data=array.array('h')
            for _ in range(180):
                amp=r.choice((0,25,1000,4500,11000))
                data.extend(int(amp*r.uniform(-1,1)) for _ in range(1600))
            return data
        x=noise()
        def save(name, samples):
            with wave.open(str(cls.root/name),'wb') as f:
                f.setparams((1,2,16000,0,'NONE',''))
                f.writeframes(samples.tobytes())
        save('pulse.wav',x)
        save('steady.wav',array.array('h',(r.randint(-6000,6000) for _ in x)))
        save('late.wav',array.array('h',[0])*7680+x)
        save('early.wav',x[7680:])
        save('other.wav',noise())
        save('quiet.wav',array.array('h',[0])*len(x))
        save('loop.wav',x[:48000]*6)
        save('drift.wav',x[:140000]+x[140320:])
        for name in ('pulse','loop','quiet','steady'):
            picture='color=black' if name=='quiet' else 'testsrc2'
            sep=':' if name=='quiet' else '='
            subprocess.run([FF,'-nostdin','-v','error','-f','lavfi','-i',picture+sep+'size=160x90:rate=25:d=18',
                            '-i',name+'.wav','-threads','2','-c:a','aac','-ar','48000',name+'.mp4'],cwd=cls.root,check=True)

    def trial(self,key,expected,*args):
        w=self.root/key
        p=subprocess.run([sys.executable,'-IBS',CORE,*args,'--work',w],cwd=self.root,capture_output=True)
        j=json.loads((w/'report.json').read_text())
        print(key,j['status'],j.get('reason',''),j.get('shift_samples',''),flush=True)
        self.assertEqual(j['status'],expected)
        self.assertEqual(p.returncode==0,expected=='ok')
        self.assertEqual((w/'candidate.wav').exists(),expected=='ok' and args[0]!='qc')
        self.assertEqual('candidate' in j,(w/'candidate.wav').exists())
        return j

    def test_sync(self):
        for name,shift in [('early',23040),('late',-23040),('pulse',0),('other',None),('loop',None),('drift',None)]:
            with self.subTest(name=name):
                j=self.trial(name,'review' if shift is None else 'ok','sync','--reference',
                             'loop.mp4' if name=='loop' else 'pulse.mp4','--source',name+'.wav')
                if shift is not None:
                    self.assertLessEqual(abs(j['shift_samples']-shift),24)
                    self.assertEqual(j['samples'],864000)

    def test_qc(self):
        self.trial('black','review','qc','--video','quiet.mp4')
        self.trial('ratio','review','qc','--video','steady.mp4','--aspect','9:16')
        self.trial('gaps','review','qc','--video','pulse.mp4','--aspect','16:9')
        self.trial('good','ok','qc','--video','steady.mp4','--aspect','16:9')

    def test_mix(self):
        for name in ('late','quiet','pulse'):
            self.trial('mix'+name,'review','mix','--voice','pulse.wav','--music',name+'.wav')
        j=self.trial('mixplain','ok','mix','--voice','pulse.wav','--music','other.wav')

        self.assertLessEqual(abs(j['lufs']+16),.5)
        self.assertLessEqual(j['peak_linear'],.891)
        self.assertEqual(j['samples'],18*48000)

    def test_review_boundaries(self):
        for name,opts in (
            ('mute',['-an']),
            ('middle',['-af', "volume=0.001:enable='between(t,5,6.3)'"]),
            ('abrupt',['-af', "volume=0:enable='gte(t,17.36)'"]),
            ('midblack',['-vf',"drawbox=color=black:t=fill:enable='between(t,6,6.32)'"])):
            with self.subTest(name=name):
                f=name+'.mp4'
                subprocess.run([FF,'-nostdin','-v','error','-i','steady.mp4',
                                *opts,'-threads','2',f],cwd=self.root,check=True)
                j=self.trial('guard-'+name,'review','qc','--video',f)
                if name=='mute':
                    self.assertIn('缺少音轨',j['reason'])
                if name in ('middle','midblack'):
                    row=next(r for r in j['skill']['checks'] if
                             r['id']==('silence' if name=='middle' else 'black'))
                    print('raw',row['id'],row['status'],row['measured'])
                    self.assertEqual(row['status'],'PASS')
                    self.assertGreater(row['measured'],0)
                self.assertNotIn('advisories',j)

    def test_paths(self):
        for i,path in enumerate(('https://invalid.invalid/file','.', 'absent')):
            self.trial('missing'+str(i),'review','qc','--video',path)
        p=subprocess.run([sys.executable,'-IBS',CORE,'qc','--video','pulse.mp4','--work',self.root],cwd=self.root,capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertFalse((self.root/'report.json').exists())

if __name__=='__main__':
    unittest.main()

"""Local, advisory edit helpers. Use only approved dry stems and ordinary media."""
import argparse, array, hashlib, json, math, os, re, signal, statistics
import subprocess, sys, tempfile, time
from pathlib import Path

# Use explicit, trusted binary directories. A missing dependency must not
# silently select a different renderer from the machine's search path.
BIN = Path(os.environ.get("AV_SKILL_BIN", "/opt/av-tools/skill")).resolve()
FF = Path(os.environ.get("AV_FFMPEG_BIN", "/opt/av-tools/media")).resolve()
PIN = '0d1ea7f3bec38f802806d2ac9e28cc6737e8e920953eba86e00cdd37486c5399'
PIN = os.environ.get("AV_SKILL_SHA256", PIN)
SKILL = BIN/'ffmpeg-skill'
RATE = 48000

class Review(Exception):
    pass

def need(ok, reason):
    if not ok:
        raise Review(reason)

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''):
            h.update(b)
    return h.hexdigest()

def number(x):
    need(type(x) in (int,float) and math.isfinite(x), '缺少有效数值')
    return x

def dot(a,b):
    return sum(map(int.__mul__,a,b))

def corr(a,b):
    return dot(a,b)/max(1,math.sqrt(dot(a,a)*dot(b,b)))

def check_rows(j, aspect, tail_check=None):
    need(j.get('ok') is True and j.get('failed') == j.get('warnings') == 0, '原检查失败、警告或状态未知')
    rows = {x['id']: x for x in j['checks']}
    need(len(rows)==len(j['checks']) and all(x['status'] in ('PASS','INFO') for x in rows.values()),'检查行异常')
    for k in 'black silence frozen first_frame frame_timing flashes dropouts'.split():
        need(rows.get(k,{}).get('status')=='PASS',k+' 待核')
        value = number(rows[k]['measured'])
        if k=='silence' and value>0 and tail_check:
            tail_check(value)
        elif k != 'first_frame':
            need(value==0,k+' 存在异常区间')
    need(-24 <= number(rows['loudness']['measured']) <= -10,'综合响度超出辅助范围')
    need(-80 < number(rows['true_peak']['measured']) <= -1,'真峰值待核')
    measured = rows['aspect']['measured']
    need(bool(re.fullmatch(r'[1-9]\d*:[1-9]\d*',measured)) and
         (not aspect or measured==aspect),'画幅不符或未知')

class Job:
    def __init__(self, work, tmp, mode):
        self.w, self.t = work, Path(tmp)
        self.data = dict(mode=mode,status='unavailable',inputs={},commands=[],
                         scope='仅机器辅助。保留原片和原音，仍需全解码、逐段复听、人工审看。')
        self.deadline = time.monotonic()+240

    def run(self,*args):
        cmd = list(map(str,args))
        env = dict(HOME=str(self.t),TMPDIR=str(self.t)+'/',XDG_CACHE_HOME=str(self.t),
                   PATH=f'{BIN}:{FF}:/usr/bin:/bin',FFMPEG_SKILL_CACHE='off',LC_ALL='C')
        rec = {'argv':cmd}
        self.data['commands'].append(rec)
        seconds = min(120,self.deadline-time.monotonic())
        if seconds<=0:
            raise TimeoutError('总时间超限')
        p = subprocess.Popen(cmd,cwd=self.t,env=env,stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        try:
            out,err = p.communicate(timeout=seconds)
        except BaseException:
            try:
                os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.communicate()
            raise
        rec.update(exit=p.returncode,stderr=err.decode(errors='replace')[-4096:])
        if cmd[0]==str(SKILL):
            (self.w/'skill.json').write_bytes(out)
        if p.returncode and cmd[0]==str(SKILL):
            self.data['skill']=json.loads(out)
            raise Review('工具显式失败，查看 skill.json')
        if p.returncode:
            raise RuntimeError(f'{cmd[0]} 退出 {p.returncode}，见 commands 和原始输出')
        return out

    def skill(self,*args):
        j=json.loads(self.run(SKILL,*args,'--json'))
        self.data['skill']=j
        need(j.get('status')=='completed' and j.get('dry_run',False) is False
             and not j.get('error') and not j.get('failed') and not j.get('warnings')
             and not j.get('diagnostics') and not j.get('warning') and j.get('passed',True) is True
             and j.get('ok',True) is True,'工具报告异常或警告')
        return j

    def probe(self,p,video=False):
        j=json.loads(self.run(FF/'ffprobe','-v','error','-protocol_whitelist','file',
            '-show_entries','stream=codec_type,channels,duration,start_time,sample_rate,width,height:format=format_name',
            '-of','json',p))
        audio=[x for x in j['streams'] if x['codec_type']=='audio']
        need(audio,'缺少音轨，待核。请检查成片是否漏封声音。')
        need(len(audio)==1,'多条音轨，需要人工指定')
        a=audio[0]
        need(a['channels'] in (1,2) and 8000<=int(a['sample_rate'])<=192000,'音轨规格待核')
        dur=float(a['duration'])
        need(0<dur<=900,'仅支持十五分钟内短片')
        if video:
            v,=[x for x in j['streams'] if x['codec_type']=='video']
            vd=float(v['duration'])
            need(0<vd<=900 and abs(dur-vd)<=0.08 and
                 abs(float(a['start_time'])-float(v['start_time']))<=0.04,'音画起点或时长偏差')
            dur=vd
        else:
            need(len(j['streams'])==1,'只接受独立单轨音频')
        return dur,j

    def source(self,name,p,video=False):
        path=Path(p)
        need(not path.is_symlink() and path.is_file() and path.stat().st_size>0,'需要本机普通文件')
        path=path.resolve()
        need(path.stat().st_size<=8*1024**3,'单文件超过 8 GiB')
        with path.open('rb') as f:
            sig=f.read(12)
        need(sig[4:8]==b'ftyp' or sig[:4] in (b'RIFF',b'RF64',b'fLaC',b'FORM') or
             sig[:3]==b'ID3' or sig[:1]==b'\xff','仅接受常见本机媒体容器')
        duration,info=self.probe(path,video)
        self.data['inputs'][name]=dict(path=str(path),sha256=sha(path),probe=info)
        return path,duration

    def ff(self,p,*args):
        return self.run(FF/'ffmpeg','-nostdin','-v','error','-xerror','-threads','2',
                        '-filter_threads','2','-protocol_whitelist','file','-i',p,'-vn',*args)

    def pcm(self,p,rate):
        return array.array('h',self.ff(p,'-ac','1','-ar',rate,'-f','s16le','-'))

    def verify(self,p,n):
        dur,info=self.probe(p)
        need(info['streams'][0]['sample_rate']=='48000' and abs(dur*RATE-n)<0.5,'候选采样数不符')
        meta=self.ff(p,'-af','ebur128=metadata=1:peak=true,ametadata=print:file=-','-f','null','-').decode()
        fields=dict(re.findall(r'lavfi.r128.(true_peak|I)=([^\s]+)',meta))
        lufs=number(float(fields['I']))
        peak=number(float(fields['true_peak']))
        self.data.update(samples=n,rate=RATE,lufs=lufs,peak_linear=peak)
        need(-32<=lufs<=-10 and 0<peak<=0.891,'候选响度或真峰值待核')

    def mix(self,a):
        self.data['condition']='仅限已确认纯干声和核准的全长配乐。不得传终混、同期带乐或多层音效。'
        v,d=self.source('voice',a.voice)
        m,e=self.source('music',a.music)
        n=round(d*RATE)
        need(d>=2 and n==round(e*RATE) and v!=m,'要求两条等长且不同的轨道，不循环补齐')
        # Whole-second silence beyond both ends of the programme protects the last partial video frame.
        padded=(math.ceil(d)+1)*RATE
        for src,name in ((v,'voice.wav'),(m,'music.wav')):
            self.ff(src,'-af',f'aresample=48000,apad=whole_len={padded}','-c:a','pcm_s24le',name)
        j=self.skill('edit','voice.wav','--music','music.wav','-o','mix.wav')
        need(j.get('passed') is True and not j.get('notes'),'混音未验证')
        p=self.t/'checked.wav'
        self.ff('mix.wav','-af',f'atrim=end_sample={n}','-c:a','pcm_s24le',p)
        self.verify(p,n)
        # Least squares in short windows: z ≈ a*voice + b*music. Reject absent or buried stems.
        x,y,z=[self.pcm(f,4000) for f in (v,m,p)]
        need(max(map(len,(x,y,z)))-min(map(len,(x,y,z)))<=1,'解码长度不同')
        rows=self.data['projection']=[]
        for i in range(0,len(z)-999,4000):
            u,b,c=[q[i:i+4000] for q in (x,y,z)]
            xx,yy,xy=dot(u,u),dot(b,b),dot(u,b)
            xc,yc=dot(u,c),dot(b,c)
            det=xx*yy-xy*xy
            need(not xx*yy or det>0.08*xx*yy,'声轨过于相似')
            g=(xc*yy-yc*xy)/det if det else xc/max(1,xx)
            h=(yc*xx-xc*xy)/det if det else yc/max(1,yy)
            voice=xx>len(u)*100**2
            music=yy>len(u)*50**2
            rows.append(dict(second=i//4000,voice=g if voice else None,music=h if music else None))
            if voice:
                need(.79<=g<=1.26,'对白增益异常')
            if music:
                need(.05<=h<=2,'音乐缺失或增益异常')
        need(any(r['voice'] for r in rows) and any(r['music'] for r in rows),'未检出双轨')
        ratio=math.sqrt(dot(y,y)/dot(x,x))*statistics.median(r['music'] for r in rows if r['music'])
        self.data['music_relative_db']=20*math.log10(ratio)
        need(-32<=self.data['music_relative_db']<=-5 and -24<=self.data['lufs'],'声部比例或响度待核')
        # Apply one linked gain after projection. Never alter sync candidates.
        measured=self.data['lufs']
        peak=self.data['peak_linear']
        gain=min(-16-measured,20*math.log10(.88/peak))
        self.data['level_match']=dict(raw_lufs=measured,raw_peak_linear=peak,
                                      target_lufs=-16,gain_db=gain)
        need(abs(measured+gain+16)<=.5,'峰值余量不足，不能安全等响到 -16 LUFS')
        out=self.t/'matched.wav'
        self.ff(p,'-af',f'volume={gain:.8f}dB:precision=double','-c:a','pcm_s24le',out)
        self.verify(out,n)
        need(abs(self.data['lufs']+16)<=.5,'等响后响度偏离目标')
        return out

    def check_tail(self,p,share):
        # silencedetect frame metadata, never infer timecodes from a display string.
        dur=float(next(x['duration'] for x in self.data['inputs']['video']['probe']['streams']
                       if x['codec_type']=='audio'))
        meta=self.ff(p,'-af','asetpts=PTS-STARTPTS,silencedetect=n=-50dB:d=0.5,ametadata=print:file=-',
                     '-f','null','-').decode()
        events=[(k,number(float(v))) for k,v in
                re.findall(r'^lavfi[.]silence_(start|end)=(\S+)',meta,re.M)]
        self.data['silence_events']=events
        need(len(events)==1 and events[0][0]=='start','静音位于片中、多段或端点不明，待复听')
        start=events[0][1]
        need(start>1 and .49<=dur-start<=.85 and abs(share-(dur-start)/dur)<.0015,
             '静音超出短尾范围或与原检查不一致')
        # Require a measured downward slope through the boundary, not an abrupt mute.
        raw=self.ff(p,'-af',f'aresample=48000,atrim=start_sample={round((start-.3)*RATE)}',
                    '-ac','2','-f','f32le','-')
        buf=array.array('f',raw)
        need(abs(len(buf)/(2*RATE)-(dur-start+.3))<.04,'片尾样本长度不符')
        blocks=[buf[i:i+9600] for i in range(0,len(buf)-9599,9600)]
        levels=[number(10*math.log10(1e-12+sum(v*v for v in b)/len(b))) for b in blocks]
        self.data['tail_rms_dbfs']=levels
        need(len(levels)>=7 and levels[0]>-50 and levels[0]-levels[5]>=14
             and all(a-b<=15 and a-b>=-2 for a,b in zip(levels[:5],levels[1:6]))
             and max(levels[3:])<=-49 and levels[-1]<=-65,
             '尾部缺少可信渐弱，不能排除突发断音')
        self.data['advisories']=[dict(start_s=start,end_s=dur,
            message=f'{start:.2f}–{dur:.2f} 秒检测到短尾淡出，请复听末字与收尾。')]

    def qc(self,a):
        p,_=self.source('video',a.video,True)
        need(p.suffix.lower()=='.mp4' and 'mp4' in self.data['inputs']['video']['probe']['format']['format_name'],'需要 MP4')
        opts=[]
        if a.aspect is not None:
            need(re.fullmatch(r'[1-9]\d*:[1-9]\d*',a.aspect),'画幅格式错误')
            opts=['--aspect',a.aspect]
        check_rows(self.skill('check',p,'--content',*opts),a.aspect,lambda share:self.check_tail(p,share))

    def sync(self,a):
        ref,d=self.source('reference',a.reference,True)
        src,e=self.source('source',a.source)
        self.data['sign']='参考时刻 = 录音时刻 + offset_seconds。正值前补静音，负值裁去录音前导。仅试听。'
        j=self.skill('multicam',ref,src,'--offsets-only')
        row,=j['sources']
        dt=number(row['offset_seconds'])
        need(.70<=number(row['confidence'])<=1 and abs(dt)<30,'偏移低置信或触及搜索边界')
        start=max(0,dt)
        overlap=min(d,e+dt)-start
        need(overlap>=6 and overlap>=.85*d,'共同范围不足')
        # Downsample both waveforms, verify signed lag locally and reject repeated patterns.
        hz=2000
        x,y=self.pcm(ref,hz),self.pcm(src,hz)
        # Compare a 4 s envelope near each anchor with other plausible times.
        def envelope(samples):
            return [sum(map(abs,samples[q:q+40])) for q in range(0,len(samples)-39,40)]
        env=envelope(y)
        points=self.data['windows']=[]
        lag=round(hz*dt)
        for f in (.15,.5,.85):
            i=round((start+overlap*f)*hz)-1200
            u=x[i:i+2400]
            def score(k):
                pos=i-lag-k
                return corr(u,y[pos:pos+len(u)])
            scores={k:score(k) for k in range(-100,101)}
            best=max(scores,key=scores.get)
            runner=max(val for k,val in scores.items() if abs(k-best)>12)
            anchor=max(0,min((i-lag)//40-70,len(env)-200))
            part=env[anchor:anchor+200]
            median=int(statistics.mean(part))
            centered=[v-median for v in part]
            competitor=max((corr(centered,[v-median for v in env[q:q+200]])
                            for q in range(max(0,anchor-1500),min(len(env)-199,anchor+1501))
                            if abs(q-anchor)>10),default=0)
            points.append(dict(time=i/hz,residual_ms=best/2,correlation=scores[best],
                               runner=runner,repetition=competitor))
            need(competitor<.94,'重复事件，无法唯一对时')
            need(scores[best]>=.65 and scores[best]-runner>.15 and abs(best)<=20,'局部歧义、弱相关或漂移')
        offsets=[r['residual_ms'] for r in points]
        need(max(offsets)-min(offsets)<=2,'局部偏移不一致')
        shift=round(RATE*(dt+statistics.median(offsets)/1000))
        self.data['shift_samples']=shift
        n=round(d*RATE)
        op=f'adelay={shift}S:all=1' if shift>=0 else f'atrim=start_sample={-shift}'
        p=self.t/'checked.wav'
        self.ff(src,'-af',f'aresample=48000,{op},asetpts=PTS-STARTPTS,apad=whole_len={n},atrim=end_sample={n}','-c:a','pcm_s24le',p)
        self.verify(p,n)
        z=self.pcm(p,hz)
        for r in points:
            i=round(r['time']*hz)
            r['aligned']=corr(x[i:i+2400],z[i:i+2400])
            need(r['aligned']>=.6,'校正后验证不通过')
        return p

def main():
    def stop(*_):
        raise TimeoutError('终止或超出辅助总时限')
    signal.signal(signal.SIGTERM,stop)
    signal.signal(signal.SIGALRM,stop)
    signal.alarm(270)
    ap=argparse.ArgumentParser()
    modes=ap.add_subparsers(dest='mode',required=True)
    for name,fields in [('mix',['voice','music']),('sync',['reference','source']),('qc',['video','aspect'])]:
        sub=modes.add_parser(name,allow_abbrev=False)
        for field in ['work']+fields:
            sub.add_argument('--'+field,required=field!='aspect')
    a=ap.parse_args()
    w=Path(a.work)
    if '..' in w.parts or not w.is_absolute() or not w.parent.is_dir():
        ap.error('work 必须是新绝对路径，父目录须存在')
    try:
        w.mkdir(mode=0o700)
    except OSError as exc:
        ap.error(str(exc))
    report={'status':'unavailable'}
    try:
        with tempfile.TemporaryDirectory(dir=w) as t:
            job=Job(w,t,a.mode)
            report=job.data
            report['skill_sha256']=sha(SKILL)
            if report['skill_sha256']!=PIN:
                raise RuntimeError('隔离工具指纹不符')
            candidate=getattr(job,a.mode)(a)
            for item in report['inputs'].values():
                need(sha(Path(item['path']))==item['sha256'],'处理期间源件变化')
            if candidate:
                report['candidate_sha256']=sha(candidate)
                os.link(candidate,w/'candidate.wav')
                report['candidate']=str(w/'candidate.wav')
        report['status']='ok'
    except Exception as exc:
        report.pop('candidate',None)
        report.update(status='review' if isinstance(exc,Review) else 'unavailable',
                      reason=f'{type(exc).__name__} {exc}')
    tmp=w/'report.partial'
    tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
    tmp.rename(w/'report.json')
    print(report['status'],report.get('reason',''),w/'report.json')
    return 0 if report['status']=='ok' else 1

if __name__=='__main__':
    sys.exit(main())

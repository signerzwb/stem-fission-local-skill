"""Local Stem Fission wrapper. No media is uploaded."""
import argparse, hashlib, json, time, os, math, sys, shutil
from pathlib import Path as P
from time import perf_counter as now
begin=now()
S=P(__file__).resolve().parent
HOME=P(os.environ.get('STEM_FISSION_HOME',P.home()/'.stem-fission-local'))
NAMES={'vocals':'人声','bass':'贝斯','drums':'鼓','other':'其他乐器','reverb':'混响'}
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verified(model,folder):
    rows=[r for r in json.loads((S/'weights.json').read_bytes()) if r['Name'].startswith('stem-fission-'+model+'-')]
    if len(rows)!=(4 if model=='v1-Large' else 2):raise RuntimeError('清单不完整')
    for r in rows:
        p=folder/r['Name']
        if not p.is_file() or p.stat().st_size!=r['Size'] or sha(p)!=r['Sha256']:
            raise SystemExit(f'未找到已校验的 {p.name}。请先运行 setup.py 准备相应权重。')
def read(p):
    x,sr=sf.read(p,dtype='float32',always_2d=True)
    if not len(x) or x.shape[1] not in (1,2) or not np.isfinite(x).all():raise ValueError('需要有效的单声道或双声道音频')
    return x,sr
def write(folder,name,x,sr):
    if not np.isfinite(x).all():raise ValueError('非有限样本')
    dest=folder/(name+'.wav')
    if dest.exists():raise FileExistsError(dest)
    sf.write(dest,x,sr,subtype='FLOAT')
def mix(d):
    a=d['drums']+d['bass']+d['other']
    return {'伴奏':a,'练唱_20%':a+.2*d['vocals'],'无鼓版':d['vocals']+d['bass']+d['other']}
def stat(x):
    return dict(peak=float(np.abs(x).max()),rms_db=round(10*math.log10(1e-16+float(np.mean(x.astype('float64')**2))),3))
def remix(folder,out,g):
    if not all(0<=v<=2 for v in g):raise ValueError('增益应在 0 至 2 之间')
    z=[read(folder/(NAMES[k]+'.wav'))for k in ('vocals','drums','bass','other')]
    if len({(y.shape,s)for y,s in z})!=1:raise ValueError('各轨长度、声道或采样率不一致')
    out.mkdir(parents=True,exist_ok=False)
    write(out,'自选混音',sum(v*x for v,(x,_) in zip(g,z)),z[0][1])
def separate(a):
    files=sorted(f for f in a.input.iterdir() if f.suffix.lower() in ('.flac','.wav','.mp3','.ogg') and f.is_file()) if a.input.is_dir() else [a.input]
    if not files or not all(f.is_file()for f in files):raise SystemExit('没有可读的输入')
    if a.model.startswith('dereverb') and not a.isolated:raise SystemExit('去混响只能处理已分离的人声，检查后再传 --isolated')
    if a.out.exists():raise FileExistsError(f'请选一个新目录，已有文件保持不动。{a.out}')
    if a.device=='cuda':
        if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported():raise SystemExit('未检测到支持 BF16 的 NVIDIA 环境。可明确选择 --device cpu，速度另计。')
        free=torch.cuda.mem_get_info()[0]/2**30
        if free<(4 if a.model=='v1-Small' else 7):raise SystemExit(f'可用显存仅 {free:.2f} GiB，稍后再试')
    sync=torch.cuda.synchronize if a.device=='cuda' else lambda:None
    started=now();verified(a.model,a.weights)
    from stem_fission import StemSeparator
    sync();t=now()
    if a.device=='cuda':torch.cuda.reset_peak_memory_stats()
    sep=StemSeparator.from_pretrained(a.model,device=a.device,weights_dir=a.weights,quality=a.quality)
    sync();ready=now()
    info=dict(model=a.model,quality=a.quality,torch=torch.__version__,device=a.device,gpu=torch.cuda.get_device_name() if a.device=='cuda' else None,precision='BF16' if a.device=='cuda' else 'FP32',verify_import_s=t-started,load_s=ready-t,launch_to_ready_s=ready-begin,items=[])
    a.out.mkdir(parents=True,exist_ok=False)
    print('ready',json.dumps(info,ensure_ascii=False),flush=True)
    def report():
        info['total_s']=now()-begin
        temp=a.out/'timing.tmp'
        temp.write_text(json.dumps(info,ensure_ascii=False,indent=2),'utf-8')
        temp.replace(a.out/'timing.json')
    for n,f in enumerate(files,1):
        tt=now();x,sr=read(f);wav=torch.from_numpy(x.T.copy())
        if a.device=='cuda':torch.cuda.reset_peak_memory_stats()
        sync();t1=now();stems=sep.separate(wav,sr);sync();t2=now()
        d={k:v.detach().cpu().numpy().T for k,v in stems.items()}
        folder=a.out/(f'{n:02d}_'+f.stem);folder.mkdir()
        for k,v in d.items():write(folder,NAMES[k],v,sr)
        if 'drums' in d:
            for k,v in mix(d).items():write(folder,k,v,sr)
        export=now()
        rec=dict(input=f.name,folder=folder.name,sr=sr,frames=len(x),seconds=len(x)/sr,infer_s=t2-t1,export_s=export-t2,read_infer_write_s=export-tt,until_export_s=export-begin)
        if a.device=='cuda':rec.update(alloc_mib=torch.cuda.max_memory_allocated()/2**20,reserved_mib=torch.cuda.max_memory_reserved()/2**20)
        rec['levels']={'original':stat(x),**{k:stat(v)for k,v in d.items()}}
        rec['input_sha256']=sha(f)
        print(n,f.name,'infer %.3fs total %.3fs'%(t2-t1,export-tt),rec.get('alloc_mib'),flush=True)
        info['items'].append(rec);report()
    report()
if __name__=='__main__':
    parser=argparse.ArgumentParser(description='分轨或按已有四轨重新混音。结果写到新文件夹。')
    parser.add_argument('input',type=P)
    parser.add_argument('--out',required=True,type=P)
    parser.add_argument('--model',choices=['v1-Small','v1-Large','dereverb-v1-Large'],default='v1-Small')
    parser.add_argument('--weights',type=P,default=HOME/'weights')
    parser.add_argument('--device',choices=['cuda','cpu'],default='cuda')
    parser.add_argument('--quality',choices=['medium','high','highest'])
    parser.add_argument('--isolated',action='store_true')
    parser.add_argument('--remix',nargs=4,type=float,metavar=('VOCAL','DRUM','BASS','OTHER'))
    a=parser.parse_args()
    import numpy as np,soundfile as sf
    if a.remix:remix(a.input,a.out,a.remix)
    else:
        import torch
        a.quality=a.quality or ('medium' if a.model=='v1-Small' else 'highest')
        separate(a)


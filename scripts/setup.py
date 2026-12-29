"""Run from a local copy of the skill. Never installs into a shared interpreter."""
from pathlib import Path as P
import argparse, hashlib, json, os, platform, shutil, subprocess as sp, sys, tempfile, urllib.request, zipfile, venv
S=P(__file__).resolve().parent
H=P(os.environ.get('STEM_FISSION_HOME',P.home()/'.stem-fission-local')).expanduser().resolve()
REV='68b464ecb92f6d6b60747e52a46279b77e401db5'
CODE='41060c5819aa4d823958127f5e4199b481ca1b079464b0426414fd2e270dc78a'
if sys.version_info<(3,11):raise SystemExit('需要 Python 3.11 或更新版本，建议 3.12。')
parser=argparse.ArgumentParser(description='检查或安装 Stem Fission 独立环境')
parser.add_argument('--model',choices=['v1-Small','v1-Large','dereverb-v1-Large','all'],default='v1-Small')
parser.add_argument('--runtime',choices=['cu130','cu128','cpu'],default='cu130')
parser.add_argument('--source',choices=['modelscope','hf'],default='modelscope')
parser.add_argument('--install',action='store_true')
parser.add_argument('--check',action='store_true',help='只核对已有权重和 Python 环境，离线')
args=parser.parse_args()
rows=[r for r in json.loads((S/'weights.json').read_bytes()) if args.model=='all' or r['Name'].startswith('stem-fission-'+args.model+'-')]
env=H/('venv-'+args.runtime);python=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
if args.check and os.environ.get('STEM_FISSION_PYTHON'):python=P(os.environ['STEM_FISSION_PYTHON'])
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def valid(p,n,sha):
    return p.is_file() and p.stat().st_size==n and digest(p)==sha
def run(*a):sp.run([str(i)for i in a],check=True)
def weights(row):
    n=row['Name'];size=row['Size'];sha=row['Sha256']
    if P(n).name!=n or not n.endswith(sha[:8]+'.pt'):raise ValueError('权重清单不合法')
    dst=H/'weights'/n
    if valid(dst,size,sha):print('SHA-256 OK',n);return
    if dst.exists():raise RuntimeError('本地文件与清单不符，请保留并移到别处后再试 '+n)
    if not args.install:raise RuntimeError('缺少已核验文件 '+n)
    base='https://modelscope.cn/models/facebook/stem-fission/resolve/master/' if args.source=='modelscope' else 'https://huggingface.co/facebook/stem-fission/resolve/main/'
    tmp=dst.with_suffix('.pt.part')
    offset=tmp.stat().st_size if tmp.exists() else 0
    if offset<size:
        req=urllib.request.Request(base+n,headers={'Range':f'bytes={offset}-','Accept-Encoding':'identity','User-Agent':'stem-fission-local/1.0'})
        with urllib.request.urlopen(req,timeout=120) as f:
            if not f.geturl().startswith('https://'):raise ValueError('仅接受 HTTPS 下载')
            if f.status==200:offset=0
            elif f.status!=206 or f.headers.get('Content-Range')!=f'bytes {offset}-{size-1}/{size}':
                raise ValueError('不符合预期的文件范围，请检查网络或换源')
            with tmp.open('ab' if offset else 'wb')as o:shutil.copyfileobj(f,o,1<<20)
    if not valid(tmp,size,sha):raise RuntimeError('校验失败，未加载。若文件不完整请重试，损坏时先移走 '+tmp.name)
    tmp.replace(dst);print('SHA-256 OK',n)
def main():
    base=next(p for p in (H,*H.parents) if p.exists())
    print('系统',platform.platform(),'Python',sys.version.split()[0],'安装位置',H,'可用 GiB',round(shutil.disk_usage(base).free/2**30,1))
    print('本次清单权重 GB',round(sum(i['Size'] for i in rows)/1e9,3),'另留运行库及输出空间')
    if shutil.which('nvidia-smi'):sp.run(['nvidia-smi','--query-gpu=name,memory.free,driver_version','--format=csv'])
    if args.check and args.install:raise SystemExit('安装和离线检查不能同时选')
    if not (args.check or args.install):print('仅预检，没有下载。');return
    if args.install:
        (H/'weights').mkdir(parents=True,exist_ok=True)
        if not python.exists():venv.create(env,with_pip=True)
        pip=[python,'-I','-m','pip','install','--disable-pip-version-check']
        run(*pip,'--index-url','https://download.pytorch.org/whl/'+args.runtime,'torch==2.11.0','torchaudio==2.11.0')
        run(*pip,'soundfile>=0.13,<1','numpy>=1.26,<3')
        with tempfile.TemporaryDirectory() as t:
            path=P(t)/'source.zip'
            with urllib.request.urlopen('https://codeload.github.com/facebookresearch/stem-fission/zip/'+REV,timeout=60) as f:path.write_bytes(f.read())
            if digest(path)!=CODE:raise ValueError('上游源码归档摘要变化，暂停，请核实版本')
            with zipfile.ZipFile(path)as z:z.extractall(t)
            run(*pip,'--no-deps',P(t)/('stem-fission-'+REV))
    if not python.is_file():raise SystemExit('尚未安装环境')
    run(python,'-I','-c','import stem_fission,torch,torchaudio,soundfile;print(torch.__version__,torchaudio.__version__,torch.cuda.is_available());'+(''if args.runtime=='cpu' else 'assert torch.cuda.is_available() and torch.cuda.is_bf16_supported()'))
    for r in rows:weights(r)
    print('运行解释器',python)
if __name__=='__main__':main()



"""Verify only the release files in this checkout or the standalone core ZIP."""
import argparse,hashlib,io,json,os,shutil,subprocess,sys,tempfile,zipfile
from pathlib import Path,PurePosixPath
R=Path(__file__).resolve().parent
def need(ok,why):
    if not ok:raise RuntimeError(str(why))
def sha(p):
    with p.open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def records(text):
    rows={}
    for line in text.splitlines():
        h,n=line.split('  ',1)
        need(len(h)==64 and n not in rows and n and not PurePosixPath(n).is_absolute() and '..' not in PurePosixPath(n).parts and ':' not in n and '\\' not in n,n)
        rows[n]=h
    return rows
def local(root,n):
    p=root/n
    need(p.resolve().is_relative_to(root.resolve()) and not p.is_symlink(),n)
    return p
def verify_files(root=R):
    rows=records((root/'SHA256SUMS').read_text(encoding='utf8'))
    for n,h in rows.items():
        p=local(root,n)
        need(p.is_file() and sha(p)==h,n)
        if p.suffix in ('.zip','.docx'):
            with zipfile.ZipFile(p)as z:
                need(z.testzip() is None,p)
                if 'SHA256SUMS' in z.namelist():
                    sub=records(z.read('SHA256SUMS').decode('utf8'))
                    need(set(sub)==set(z.namelist())-{'SHA256SUMS'},p)
                    for k,digest in sub.items():
                        need(hashlib.sha256(z.read(k)).hexdigest()==digest,(p,k))
    print('Verified',len(rows),'file hashes and embedded manifests.',flush=True)
def run(cwd,*args):
    subprocess.run([sys.executable,'-B',*map(str,args)],cwd=cwd,check=True)
def restore_parasitics():
    for f in json.loads((R/'parasitics.json').read_text()):
        out=local(R,f['file'])
        if not out.exists():
            with tempfile.NamedTemporaryFile(dir=out.parent,delete=False)as stream:
                tmp=Path(stream.name)
                for n in f['parts']:
                    with local(R,n).open('rb')as piece:shutil.copyfileobj(piece,stream,2**20)
            need(sha(tmp)==f['sha256'],out)
            try:
                with tmp.open('rb')as src,out.open('xb')as dest:shutil.copyfileobj(src,dest,2**20)
            finally:tmp.unlink()
        need(sha(out)==f['sha256'],out)
        print('Verified parasitics',f['file'],flush=True)
def main():
    need(__debug__,'Run without -O')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full',action='store_true',help='Also check event traces and the available physical evidence')
    parser.add_argument('--files-only',action='store_true',help='Only verify file and archive checksums')
    opt=parser.parse_args()
    verify_files()
    if opt.files_only:return
    os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    x=(R/'SSHTA_X_IEEE_Paper.pdf').is_file()
    for name in ['check_results.py','check_pins.py','memory/check.py']:run(R,'validation/fresh/'+name)
    if not x:run(R,'validation/baseline_reproduction/most/test_most_sanity.py')
    if opt.full:
        if x:
            need((R/'parasitics.json').is_file(),'Use the complete Git checkout for --full.')
            restore_parasitics()
            for name in ['integration/sram15/verify.py','research-review-16/check.py','research-17/check_config.py','extension/check.py','integration/check.py']:
                run(R,'validation/'+name)
        with tempfile.TemporaryDirectory()as d:
            d=Path(d)
            for s in ['integration/memory','integration/calibration','extension/memory']:
                shutil.copytree(R/'validation'/s,d/s)
            run(d/'integration/memory','verify.py')
            run(d/'integration/calibration','fit.py')
            run(d/'extension/memory','check.py','data')
            for n in ['integration/memory/results.csv','integration/calibration/fit.csv','extension/memory/data/sensitivity.csv']:
                need(sha(d/n)==sha(R/'validation'/n),n)
            if x:
                p=R/'validation/research-17'
                shutil.copytree(p,d/'study')
                run(d/'study','verify.py')
                need(sha(p/'timing.csv')==sha(d/'study/timing.csv'),'timing.csv')
    print('Evidence checks passed. The recorded engineering limitations still apply.')
if __name__=='__main__':main()

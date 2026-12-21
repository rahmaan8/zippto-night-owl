"""Run from the repo root. No network calls unless --download is given."""
import argparse,hashlib,io,zipfile
from pathlib import Path
from urllib.request import urlopen
import duckdb
from src.checks import audit
from src.experiment import analyse
from src.exports import answer_table,dashboard

URL='https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip'
SHA='51695f151f550dbf3268389acac242c2fae7973002977125c353b34df342946e'
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--download',action='store_true')
    p.add_argument('--zip',type=Path)
    args=p.parse_args()
    if args.download or args.zip:
        raw=args.zip.read_bytes() if args.zip else urlopen(URL,timeout=120).read()
        if hashlib.sha256(raw).hexdigest()!=SHA:
            raise ValueError('Archive checksum differs from v1.1. Inspect before running.')
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            for name in ['orders.csv','customers.csv','riders.csv','stores.csv','cost_rider_by_hour.csv',
                         'experiment_assignment.csv','cost_sheet.json','README.md','questions.md']:
                z.extract(name,'raw')
    out=Path('results')
    out.mkdir(exist_ok=True)
    Path('dashboard').mkdir(exist_ok=True)
    with duckdb.connect('night.duckdb') as c:
        def sql(name): return c.execute(Path('sql/'+name+'.sql').read_text())
        sql('01_model')
        audit(c,out)
        answer_table(c,out)
        sql('03_economics').df().to_csv(out/'economics.csv',index=False,float_format='%.6f')
        analyse(sql('04_users').df(),out)
        dashboard(c,out)
        print('All checks passed. See results/answers.md.')
if __name__=='__main__': main()

from pathlib import Path
import csv,json,re
import pandas as pd

def answer_table(c,out):
    text=Path('sql/02_answers.sql').read_text()
    rows=[]
    chunks=re.split(r'^-- Q(\d+) \| (.+)\n',text,flags=re.M)
    for i in range(1,len(chunks),3):
        num,title,sql=chunks[i:i+3]
        result=c.execute(sql.strip())
        labels=[v[0] for v in result.description]
        answers=result.fetchall()
        lines=[]
        for line in answers:
            pairs=[]
            for label,v in zip(labels,line):
                if isinstance(v,float):
                    digits=2 if label.endswith('_inr') else 4 if label.endswith('_pct') else 6
                    v=f'{v:.{digits}f}'
                pairs.append(f'{label} = {v}')
            lines.append(', '.join(pairs))
        rows.append([num,title,' / '.join(lines),sql.strip()])
    assert len(rows)==12
    with (out/'answers.csv').open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['Q','Question','Answer','DuckDB SQL'])
        w.writerows(rows)
    md=['# Answers and executable SQL','',
        'Run [the model](../sql/01_model.sql) first. The [12 queries](../sql/02_answers.sql) use delivered orders in IST. Amounts are INR. Q10 and Q11 use all raw records.','',
        '| No. | Question | Answer | Query |','|---|---|---|---|']
    for num,title,answer,sql in rows:
        safe=sql.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('\n','<br>')
        md.append(f'| {num} | {title} | {answer} | <code>{safe}</code> |')
    (out/'answers.md').write_text('\n'.join(md)+'\n')

def dashboard(c,out):
    # Allocating fixed charges to orders exactly reconciles here because the
    # calendar audit found zero empty nights. Fail closed if the source changes.
    assert c.execute('SELECT count(*) FROM store_nights WHERE orders=0').fetchone()[0]==0
    sql=Path('sql/05_dashboard.sql').read_text()
    df=pd.concat([c.execute(sql.replace('{geo}',geo)).df()
                  for geo in ["'All'","city","store_id"]],ignore_index=True)
    assert not df.duplicated(['area','period','week_no','experiment']).any()
    for col in ['orders','buyers','repeaters','ontime']: df[col]=df[col].astype(int)
    for band in ['Night','Day','All']:
        row=df.query("area=='All' and period==@band and week_no==0 and experiment=='All'").iloc[0]
        cost=c.execute("SELECT sum(cm) FROM ledger WHERE band=? OR ?='All'",[band,band]).fetchone()[0]
        assert abs(row.cm-float(cost))<0.001
    stores=dict(c.execute('SELECT store_id,city FROM stores ORDER BY store_id').fetchall())
    data={'columns':list(df.columns),'cells':json.loads(df.to_json(orient='values',double_precision=6)),
          'stores':stores}
    for name in ['weekly','forecast','experiment','daytime']:
        data[name]=json.loads(pd.read_csv(out/(name+'.csv')).to_json(orient='records'))
    Path('dashboard/data.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False))
    print('Verified dashboard cells:',len(df))

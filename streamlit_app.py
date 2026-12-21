"""Night Owl in Streamlit. Only the precomputed aggregate cells are public."""
import json, re
from pathlib import Path
import streamlit as st

GITHUB='https://github.com/rahmaan8/zippto-night-owl'
st.set_page_config(page_title='Night Owl · Zippto',page_icon='🌙',layout='wide')
@st.cache_data
def load():
    raw=json.loads((Path(__file__).parent/'dashboard'/'data.json').read_text())
    cells={tuple(row[:4]):dict(zip(raw['columns'],row)) for row in raw['cells']}
    return raw,cells

data,cells=load()
cities=sorted(set(data['stores'].values()))
def cash(n):return ('−' if n<0 else '')+f'₹{abs(n):,.2f}'
def metrics(r):
    n=r['orders']
    return {'Orders':f'{n:,}', 'GMV':cash(r['gmv']), 'AOV':cash(r['gmv']/n),
            'CM / order':cash(r['cm']/n),'Repeat':f"{100*r['repeaters']/r['buyers']:.2f}%",
            'On time':f"{100*r['ontime']/n:.2f}%", 'Total CM':cash(r['cm']),
            'Net GMV':cash(r['gmv']-r['refunds']),'Refund rate':f"{100*r['refunds']/r['gmv']:.2f}%"}
def chart(vals,labels,kind='orders'):
    low=min(0,min(vals)); high=max(0,max(vals)); span=high-low or 1
    zero=100*high/span
    bars=[]
    for i,(v,label) in enumerate(zip(vals,labels)):
        tag=cash(v) if kind=='margin' else f'{v:.2f}%' if kind=='lift' else f'{v:,.0f}'
        height=100*abs(v)/span
        top=zero-height if v>=0 else zero
        color='#6651CE' if v>=0 else '#D96849'
        alpha=.45 if week and i+1!=week else 1.
        bars.append(f"""<div class="slot">
         <div class="stick" style="background:{color};height:{height}%;top:{top}%;opacity:{alpha}"></div>
         <div class="barvalue" style="top:{top-17 if v>=0 else top+height+2}%">{tag}</div>
         <div class="barlabel">{label}</div></div>""")
    st.html(f"""<div class="chartbox"><div class="barframe">
      <div class="zeroline" style="top:{zero}%"></div>{''.join(bars)}</div></div>""")

def html_table(headers,rows):
    head=''.join(f'<th style="white-space:nowrap;padding:10px">{v}</th>' for v in headers)
    body=''.join('<tr>'+''.join(f'<td style="padding:9px;white-space:nowrap">{v}</td>' for v in row)+'</tr>' for row in rows)
    st.html(f'<div style="overflow:auto"><table style="min-width:100%;font-size:15px;text-align:right"><thead style="background:#242348;color:white"><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')

st.html("""
<style>
.stMainBlockContainer{padding-top:2.7rem!important;max-width:1350px!important;padding-bottom:3rem!important}
.stApp{background:#f6f7fc;color:#1a2440}
[data-testid=stHeader]{background:transparent!important;height:2rem!important}
[data-testid=stMetric]{background:white;border-color:#E0E3EE;padding:12px 17px!important;border-radius:12px}
[data-testid=stMetricValue]{font-size:clamp(1.1rem,2.35vw,1.85rem);font-weight:650;letter-spacing:-.035em;color:#192441}
[data-testid=stMetricLabel] p{font-size:.91rem;color:#505B78}
[data-testid=stSelectbox] [data-baseweb=select]>div{background:white;border:1px solid #DADDEB}
[data-testid=stTabs] button p{font-size:1rem;font-weight:600}
[data-testid=stTabs] [role=tablist]{gap:1.6rem}
.owl-head{background:#19223F;color:white;display:flex;align-items:center;flex-wrap:wrap;gap:12px 18px;padding:21px 25px;border-radius:14px}
.owl-moon{display:block;width:39px;height:39px;border-radius:50%;box-shadow:inset 12px -6px #bfb4ff;transform:rotate(-22deg);margin-right:2px}
.owl-head strong{font-size:2rem;line-height:1.2;color:white;letter-spacing:-.04em}
.owl-head .sub{font-size:.88rem;color:#d6d7ef;margin:4px 0 0}
.owl-head .links{display:flex;flex-wrap:wrap;gap:18px;margin-left:auto}
.owl-head a{color:white;font-size:.9rem;text-decoration:underline;text-underline-offset:4px}
.chartbox{width:100%;overflow:auto;padding:3px 0 0}
.barframe{display:flex;position:relative;min-width:490px;height:144px;margin:30px 0 50px;background:repeating-linear-gradient(to top,#E4E7F1 0,#E4E7F1 1px,transparent 1px,transparent 36px)}
.zeroline{position:absolute;left:0;right:0;border-top:1px solid #8290AC}
.slot{position:relative;flex:1;text-align:center}
.stick{position:absolute;left:21%;width:58%;border-radius:4px}
.barvalue,.barlabel{position:absolute;width:100%;font-weight:600;font-size:.84rem;color:#223153;font-variant-numeric:tabular-nums}
.barlabel{color:#55607C;top:120%;font-weight:500}
.bridge{background:#fff;border-radius:12px;padding:16px 20px;border:1px solid #E0E3EE}
.bridge .pair{display:flex;justify-content:space-between;font-size:.94rem;line-height:1.7;color:#45516F;gap:12px}
.bridge .total{margin-top:8px;padding-top:10px;border-top:1px solid #DADDEB;font-size:1.1rem;font-weight:bold}
.bridge .emph{font-weight:600}
@media(max-width:720px){.owl-head{padding:18px}.owl-head .links{margin-left:0;gap:14px}.owl-moon{display:none}.stMainBlockContainer{padding:2.2rem 1rem!important}[data-testid=stMetricValue]{font-size:1.45rem}}
</style>""")
st.html(f"""<div class="owl-head"><div class="owl-moon"></div><div><strong>Zippto / Night Owl</strong>
  <div class="sub">Delivery economics &nbsp; · &nbsp; 28 Sep – 22 Nov 2026 &nbsp; · &nbsp; IST</div></div>
  <div class="links"><a href="{GITHUB}/blob/main/report/CFO-Memo.pdf" target="_blank">CFO memo</a>
  <a href="{GITHUB}/blob/main/report/Zippto-Night-Owl.pdf" target="_blank">Report</a>
  <a href="{GITHUB}/blob/main/results/answers.md" target="_blank">Answers &amp; SQL</a><a href="https://zippto-night-owl-rs-26.epicjet512.chatgpt.site/lite.html" target="_blank">Quick view</a></div></div>""")
a,b,c,d=st.columns(4)
city=a.selectbox('City',['All']+cities)
band=b.selectbox('Hour band',['Night','Day','All'],format_func=lambda x:{'Night':'Night · 00–04','Day':'Day · 04–24','All':'All hours'}[x])
week=c.selectbox('Week',range(9),format_func=lambda x:'All weeks' if not x else f"W{x} · {data['weekly'][x-1]['week_start']}")
arm=d.selectbox('Experiment group',['All','control','free_delivery'],format_func=lambda x:x.replace('_',' ').title())
stores=[k for k,v in data['stores'].items() if city==v and (k,band,week,arm) in cells]
area=city
if city!='All':
    area=st.selectbox('Drill down to a store',[city]+stores,format_func=lambda x:'All stores' if x==city else x)
r=cells[area,band,week,arm]; m=metrics(r)
for i,k in enumerate(list(m)[:6]):
    if i%3==0: cols=st.columns(3)
    cols[i%3].metric(k,m[k],border=True)
st.caption(f"{r['repeaters']:,} of {r['buyers']:,} customers had at least two deliveries within the selected slice. On time means delivery within the recorded promise.")
overview,exp,forecast,ask=st.tabs(['Performance','Fee experiment','Forecast','Ask the data'])
with overview:
    trend,bridge=st.columns([1.65,1],gap='large')
    with trend:
        st.subheader('Weekly performance')
        typ=st.radio('Weekly metric',['Orders','CM / order'],horizontal=True,label_visibility='collapsed')
        seq=[cells[area,band,k,arm] for k in range(1,9)]
        chart([v['orders'] if typ=='Orders' else v['cm']/v['orders'] for v in seq],['W'+str(i) for i in range(1,9)],'orders' if typ=='Orders' else 'margin')
    with bridge:
        st.subheader('Margin per order')
        cost=[('Goods margin',.22*(r['gmv']-r['discount'])),('Delivery fee',r['fee']),
              ('Net revenue',r['revenue']),('Rider',-r['rider']),('Packaging',-r['packaging']),
              ('Store',-r['fixed']),('Contribution',r['cm'])]
        lines=''
        for label,v in cost:
            cl='total' if label=='Contribution' else 'emph' if label=='Net revenue' else ''
            tint=('#B83E27' if v<0 else '#02796C') if cl=='total' else '#192441'
            lines+=f'<div class="pair {cl}"><span>{label}</span><span style="color:{tint}">{cash(v/r["orders"])}</span></div>'
        st.html('<div class="bridge">'+lines+'</div>')
    st.subheader('City comparison' if city=='All' else 'Store comparison')
    names=cities if city=='All' else stores
    html_table(['City' if city=='All' else 'Store']+list(m)[:6],
        [[name]+list(metrics(cells[name,band,week,arm]).values())[:6] for name in names])
    st.caption('Select a city above to drill down to its stores. Weekly context keeps all eight weeks. The table compares peers within the current city.')
    with st.expander('View margin calculation and refunds'):
        st.write('Revenue equals 22% of (GMV less discounts) plus fees. Fixed cost is ₹2,300 per open store-night, shared across its deliveries. All 896 store-nights had orders.')
        html_table(['Measure','Total','Per order'],[[k.title(),cash(r[k]),cash(r[k]/r['orders'])] for k in ['gmv','discount','fee','revenue','rider','packaging','fixed','cm','refunds']])
        st.write('Net GMV',m['Net GMV'],' · Refund rate',m['Refund rate'])
with exp:
    st.subheader('National night experiment · all 42,000 assigned users')
    st.write('The waiver lifted orders per assigned user by 14.85% (95% CI 10.09% to 19.83%). It reduced variable contribution by ₹12.48 per user. Conversion and AOV changes were inconclusive.')
    st.subheader('Weekly lift in night orders per assigned user (%)')
    chart([w['lift_pct'] for w in data['weekly']],['W'+str(i) for i in range(1,9)],'lift')
    st.caption('The lift fell from 31.90% in weeks 1–2 to 3.67% in weeks 7–8. The late interval includes zero.')
    html_table(['Outcome','Control','Free','Change','95% CI','p'],[[t['metric'],f"{t['control']:.4f}",f"{t['free']:.4f}",f"{t['diff']:+.4f}",f"{t['lo']:.4f} to {t['hi']:.4f}",'<0.001' if t['p']<.001 else f"{t['p']:.3f}"] for t in data['experiment']])
    st.caption('These fixed trial estimates include zero-order customers. The report explains baseline checks, the within-user contrast and the limits of the test.')
with forecast:
    st.subheader('Night demand · all cities')
    st.write('With unchanged stores and prices, the four weeks after 22 November are projected at 14,152 orders. A last-week forecast performed best on four rolling tests. The ranges are approximate.')
    html_table(['Week','Start','Orders','Lower 95%','Upper 95%'],[[v['week'],v['week_start'],v['orders'],round(v['lo95']),round(v['hi95'])] for v in data['forecast']])
def respond(q):
    q=q.lower()
    if 'worst' in q or 'lowest' in q or 'best' in q or 'highest' in q:
        if 'margin' not in q and 'cm' not in q:return 'I can rank cities by margin per order. Ask for the lowest night margin.'
        period='Night' if 'night' in q else 'Day' if 'day' in q else band
        results=[cells[v,period,week,arm] for v in cities]
        fn=min if 'worst' in q or 'lowest' in q else max
        item=fn(results,key=lambda v:v['cm']/v['orders'])
        return f"{period} · {arm} · {('W'+str(week)) if week else 'all weeks'} — {item['area']} has the {'lowest' if fn==min else 'highest'} contribution at {metrics(item)['CM / order']} per order."
    if 'lift' in q or 'experiment' in q: return 'All cities, all weeks · free delivery lifted night orders per assigned user 14.85% (95% CI 10.09% to 19.83%).'
    if 'forecast' in q:return 'All cities · 14,152 projected night orders from 23 November to 20 December, with an approximate 95% range of 12,853 to 15,451.'
    z=next((v for v in cities if v.lower() in q),area)
    t='Night' if 'night' in q else 'Day' if 'day' in q else band
    g='control' if 'control' in q else 'free_delivery' if 'free' in q else arm
    w=re.search(r'\bw(?:eek)?\s*(\d+)',q)
    w=int(w[1]) if w else week
    if (z,t,w,g) not in cells:return 'No deliveries match those filters. Try another week or select all stores.'
    names=[('net gmv','Net GMV'),('refund','Refund rate'),('repeat','Repeat'),('on time','On time'),('on-time','On time'),('aov','AOV'),('average order','AOV'),('total margin','Total CM'),('margin','CM / order'),('cm','CM / order'),('gmv','GMV'),('order','Orders')]
    name=next((n for s,n in names if s in q),None)
    if name is None:return 'Ask about orders, GMV, AOV, margin, repeats, refunds, on-time delivery, lift or forecast.'
    return f"{z} · {t} · {g.replace('_',' ')} · {('W'+str(w)) if w else 'all weeks'} — {name} = {metrics(cells[z,t,w,g])[name]}"
with ask:
    st.caption('A rule-based lookup using the active filters. Ask one metric at a time, e.g. “Night margin in Mumbai week 2”.')
    if 'history' not in st.session_state:st.session_state.history=[]
    with st.form('ask',clear_on_submit=True):
        q=st.text_input('Your question',max_chars=160)
        if st.form_submit_button('Ask') and q.strip():st.session_state.history.append((q,respond(q)))
    for q,a in reversed(st.session_state.history[-6:]):
        st.text(q);st.info(a)

"""Independent pandas reconciliation of all 12 answers plus every dashboard cell."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

def verify():
    raw=Path('raw')
    o=pd.read_csv(raw/'orders.csv')
    utc=o.source_system.eq('legacy_pos')
    assert utc.sum()==102224
    assert o.duplicated('order_id').sum()==3702
    # Use a separate parser, last copy and explicit alias dictionary.
    ts=pd.to_datetime(o.created_at,utc=True,format='mixed')
    o['ist']=ts.dt.tz_localize(None).where(~utc,ts.dt.tz_convert('Asia/Kolkata').dt.tz_localize(None))
    o['city']=o.city.str.strip().str.lower().replace({'blr':'bengaluru','bangalore':'bengaluru',
           'bombay':'mumbai','gurgaon':'gurugram','hyd':'hyderabad'}).str.title()
    o=o.drop_duplicates('order_id',keep='last').query('~is_test')
    ref=o.loc[o.status=='REFUNDED'].copy()
    ref.index=ref.order_id.str.removesuffix('-R')
    o=o.loc[o.status=='DELIVERED'].copy()
    assert len(o)==316981 and o.order_id.is_unique
    o['refund']=-o.order_id.map(ref.gmv).fillna(0)
    launch=pd.Timestamp('2026-09-28')
    post=o.loc[o.ist>=launch].copy()
    post['wk']=1+(post.ist-launch).dt.days//7
    post['h']=post.ist.dt.hour
    post['band']=np.where(post.h<4,'Night','Day')
    post['date']=post.ist.dt.date
    post['on_time']=post.delivered_minutes.le(post.promised_minutes)
    post['net']=post.gmv-post.refund
    a=pd.read_csv(raw/'experiment_assignment.csv').set_index('customer_id')
    post['arm']=post.customer_id.map(a.experiment_group)
    assert len(post)==173726
    assert post.groupby('city').net.sum().round(2).sort_values(ascending=False).to_dict()=={
        'Bengaluru':32123771.74,'Mumbai':29164027.49,'Gurugram':17017372.66,'Hyderabad':16815852.52}
    night=post.band.eq('Night')
    assert round(100*night.mean(),4)==16.8904
    counts=post[night].groupby('customer_id').size()
    assert (len(counts),sum(counts>=2))==(8968,7687)
    rates=counts.reindex(a.index,fill_value=0).groupby(a.experiment_group).mean()
    assert rates.round(6).to_dict()=={'control':.650129,'free_delivery':.746706}
    assert round(100*(rates.free_delivery/rates.control-1),4)==14.855
    post['rev']=.22*(post.gmv-post.discount)+post.delivery_fee
    post['rider']=np.select([night,post.h.lt(6)|post.h.ge(22)],[58.,42.],default=34.)
    post['store']=0.
    post.loc[night,'store']=2300/post[night].groupby(['store_id','date']).gmv.transform('size')
    post['cm']=post.rev-post.rider-7-post.store
    assert np.isclose(post.store.sum(),2300*16*56)
    for ix,expected in [(night,(475.08,80.3122,2.7188,-21.52)),(~night,(575.30,66.584,1.8104,97.17))]:
        b=post[ix]
        assert (round(b.gmv.mean(),2),round(100*b.on_time.mean(),4),
                round(100*b.refund.sum()/b.gmv.sum(),4),round(b.cm.mean(),2))==expected
    costs=post[night].groupby('city').cm.mean()
    assert costs.idxmin()=='Hyderabad' and round(costs.min(),2)==-52.14
    cube=json.loads(Path('dashboard/data.json').read_text())
    refs={tuple(row[:4]):row[4:] for row in cube['cells']}
    # Independent aggregation. Each level recomputes buyer counts from the slice.
    for geo in [None,'city','store_id']:
        for mask in range(8):
            fields=[k for i,k in enumerate([geo,'band','wk','arm']) if k and (i==0 or mask & (1<<(i-1)))]
            it=post.groupby(fields) if fields else [((),post)]
            for key,f in it:
                filters=dict(zip(fields,key if isinstance(key,tuple) else (key,)))
                lookup=(filters.get(geo,'All'),filters.get('band','All'),filters.get('wk',0),filters.get('arm','All'))
                obs=refs.pop(lookup)
                buyers=f.customer_id.value_counts()
                values=[len(f),len(buyers),sum(buyers>=2),f.on_time.sum(),f.gmv.sum(),f.refund.sum(),f.discount.sum(),
                        f.delivery_fee.sum(),f.rev.sum(),f.rider.sum(),7*len(f),f.store.sum(),f.cm.sum()]
                assert np.allclose(obs,values,atol=1e-5,rtol=0),lookup
    assert not refs
    print('Verified all 12 answers and',len(cube['cells']),'aggregate cells independently.')
if __name__=='__main__':verify()

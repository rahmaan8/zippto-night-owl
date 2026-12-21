"""All tests use users, including zero-order users, as independent units."""
import numpy as np
import pandas as pd
from scipy.stats import norm, chisquare, chi2_contingency, t

def analyse(u, out):
    free=(u.arm=='free_delivery').to_numpy()
    masks=(~free,free)
    unit=np.ones(len(u))
    def ratio(y,x=unit):
        # Linearised ratio-of-totals SE; x=1 is an ordinary user mean.
        y,x=np.asarray(y,float),np.asarray(x,float)
        vals=[]
        for ix in masks:
            a,b=y[ix],x[ix]
            mean=a.sum()/b.sum()
            se=((a-mean*b)/b.mean()).std(ddof=1)/np.sqrt(len(a))
            vals.append((mean,se))
        (c,sc),(f,sf)=vals
        d=f-c
        se=np.hypot(sc,sf)
        ans=dict(control=c,free=f,diff=d,se=se,lo=d-1.96*se,hi=d+1.96*se,
                 p=2*norm.sf(abs(d/se)) if se else np.nan)
        if min(f,c)>0:
            s=np.hypot(sf/f,sc/c)
            ans.update(lift_pct=100*(f/c-1),lift_lo=100*(f/c*np.exp(-1.96*s)-1),
                       lift_hi=100*(f/c*np.exp(1.96*s)-1))
        return ans
    balance=[]
    for k,x in [('Pre orders',u.pre_orders),('Pre GMV',u.pre_gmv),
                ('Pre active',u.pre_orders.gt(0)*1.),('Tenure days',u.tenure)]+[
                    (city,(u.city==city)*1.) for city in sorted(u.city.unique())]:
        r=ratio(x)
        sd=np.sqrt((x[free].var()+x[~free].var())/2)
        balance.append(dict(metric=k,smd=r['diff']/sd,**r))
    pd.DataFrame(balance).to_csv(out/'balance.csv',index=False)
    groups=u.groupby('arm').agg(assigned=('n','size'),orders=('n','sum'),
        buyers=('n',lambda x:int((x>0).sum())),repeaters=('n',lambda x:int((x>=2).sum())),
        night_gmv=('g','sum'),night_variable_cm=('v','sum'),night_allocated_cm=('m','sum'))
    groups.to_csv(out/'arms.csv')
    tests={'50/50 split':chisquare(groups.assigned).pvalue,
           'City mix':chi2_contingency(pd.crosstab(u.city,u.arm))[1]}
    pd.Series(tests,name='p').rename_axis('test').to_csv(out/'randomisation.csv')
    buy=1.*u.n.gt(0)
    early=(u.w1+u.w2)/2
    late=(u.w7+u.w8)/2
    outcomes={
        'Conversion (pp)':ratio(100*buy),
        'Orders / assigned':ratio(u.n),
        'Orders / buyer':ratio(u.n,buy),
        'Repeat among buyers (pp)':ratio(100.*u.n.ge(2),buy),
        'AOV':ratio(u.g,u.n),
        'Variable CM / order':ratio(u.v,u.n),
        'Allocated CM / order':ratio(u.m,u.n),
        'Allocated CM / assigned':ratio(u.m),
        'Variable CM / assigned':ratio(u.v),
        'Day orders / assigned':ratio(u.day_n),
        'All hours variable CM / assigned':ratio(u.all_v),
        'Weeks 1-2 mean':ratio(early),
        'Weeks 7-8 mean':ratio(late),
        'Late minus early':ratio(late-early),
    }
    pd.DataFrame(outcomes).T.rename_axis('metric').to_csv(out/'experiment.csv')
    # Sensitivity for baseline imbalances. All controls are pretreatment.
    X=np.column_stack([unit,free,u.pre_orders,u.pre_gmv,u.pre_orders.gt(0),u.tenure,
                       pd.get_dummies(u.city,drop_first=True,dtype=float)]).astype(float)
    inv=np.linalg.inv(X.T@X)
    adjusted=[]
    for metric,y in [('Orders / assigned',u.n),('Conversion (pp)',100*buy),
                     ('Variable CM / assigned',u.v),('Day orders / assigned',u.day_n)]:
        beta=np.linalg.lstsq(X,y,rcond=None)[0]
        resid=np.asarray(y)-X@beta
        Z=X*resid[:,None]
        se=np.sqrt((inv@(Z.T@Z)@inv)[1,1]*len(X)/(len(X)-X.shape[1]))
        b=beta[1]
        adjusted.append(dict(metric=metric,diff=b,se=se,lo=b-1.96*se,hi=b+1.96*se,
                             p=2*norm.sf(abs(b/se))))
    pd.DataFrame(adjusted).to_csv(out/'adjusted.csv',index=False)
    weeks=[]
    for i in range(1,9):
        n=u['w'+str(i)]
        weeks.append(dict(week=i,week_start=(pd.Timestamp('2026-09-28')+
                          pd.Timedelta(weeks=i-1)).date(),orders=int(n.sum()),
                          control_orders=int(n[~free].sum()),free_orders=int(n[free].sum()),
                          **ratio(n)))
    pd.DataFrame(weeks).to_csv(out/'weekly.csv',index=False)
    cohorts=u.groupby(u.n.gt(0).rename('night_buyer')).agg(users=('arm','size'),
            pre_day=('pre_orders','mean'),post_day=('day_n','mean'))
    cohorts['change']=cohorts.post_day-cohorts.pre_day
    cohorts.to_csv(out/'daytime.csv')
    # Forecast weekly orders under an unchanged 50/50 fee policy. The last four
    # weeks exclude the initial promotion spike. Show both model and benchmarks.
    y=np.array([w['orders'] for w in weeks])
    back=[]
    for i in range(4,8):
        back.append({'week':i+1,'actual':y[i],'last_week':y[i-1],
                     'mean4':y[i-4:i].mean(),'all_so_far':y[:i].mean()})
    back=pd.DataFrame(back)
    back.to_csv(out/'backtest.csv',index=False)
    print('Rolling one-week MAE',back[['last_week','mean4','all_so_far']].sub(back.actual,axis=0).abs().mean())
    # Driftless random walk (best one-step MAE), variance from observed changes.
    sigma=np.sqrt(np.mean(np.diff(y).astype(float)**2))
    naive=[]
    for i in range(1,5):
        h=1.96*sigma*np.sqrt(i)
        naive.append([i+8,(pd.Timestamp('2026-11-23')+pd.Timedelta(weeks=i-1)).date(),
                      y[-1],y[-1]-h,y[-1]+h])
    h=1.96*sigma*np.sqrt(sum(k*k for k in range(1,5)))
    naive.append(['Total','2026-11-23',4*y[-1],4*y[-1]-h,4*y[-1]+h])
    pd.DataFrame(naive,columns=['week','week_start','orders','lo95','hi95']).to_csv(
        out/'forecast.csv',index=False)
    # Stable-level alternative. Predictive t interval with independent weekly noise.
    recent=y[-4:]
    mean=recent.mean()
    forecast=[]
    for i in range(4):
        h=t.ppf(.975,3)*recent.std(ddof=1)*np.sqrt(1+1/4)
        forecast.append(dict(week=i+9,week_start=(pd.Timestamp('2026-11-23')+
                        pd.Timedelta(weeks=i)).date(),orders=mean,lo95=mean-h,hi95=mean+h))
    h=t.ppf(.975,3)*recent.std(ddof=1)*np.sqrt(4+16/4)
    forecast.append(dict(week='Total',week_start='2026-11-23',orders=4*mean,lo95=4*mean-h,hi95=4*mean+h))
    pd.DataFrame(forecast).to_csv(out/'forecast_mean4.csv',index=False)

"""Causal early-mover research, separate from registered execution/production alerts.

A dated, hashed scanner artifact is the input. No imputation of missing sessions,
news causality inference, historical PIT assertion, or order authorization.
"""
from __future__ import annotations
import argparse, hashlib, json, os
from pathlib import Path
import numpy as np
import pandas as pd
from radar import session_calendar
from phase6.pipeline import load_snapshot

HORIZON=20
TOP=5
COOLDOWN=20
WEIGHTS={'rs20':.30,'acceleration':.25,'volume_ratio':.20,'compression':.15,'close_strength':.10}
METHODS=('relative_strength','volume_only','early_composite')


def valid(d):
    cols=['Open','High','Low','Close','Volume']; x=d[cols]
    return (np.isfinite(x).all(axis=1)&x.gt(0).all(axis=1)&(x.High>=x[['Open','Low','Close']].max(axis=1))&(x.Low<=x[['Open','High','Close']].min(axis=1)))


def features(frame, benchmark, sessions):
    """Each feature is a function of the current/past session exclusively."""
    d=frame.reindex(sessions);b=benchmark.Close.reindex(sessions)
    c,h,l,v=d.Close,d.High,d.Low,d.Volume
    ok=valid(d);b_ok=np.isfinite(b)&b.gt(0)
    # Never interpret an invalid or nontrading bar as a holiday; require an exact window.
    clean=ok.rolling(31).sum().eq(31)&b_ok.rolling(21).sum().eq(21)
    for date in frame.attrs.get('quarantine',[]):
        # Quarantine metadata is a list of dated exceptions in archived scanner inputs.
        if isinstance(date,str) and date in d.index.astype(str):
            clean &= ~pd.Series(d.index==pd.Timestamp(date),index=d.index).rolling(31,min_periods=1).max().astype(bool)
    if frame.attrs.get('price_repairs'):clean[:]=False
    # Exclude large unexplained adjustment jumps in any evaluation prefix.
    clean &= c.pct_change(fill_method=None).abs().rolling(30).max().le(.25)
    rs20=c/c.shift(20)-b/b.shift(20);rs5=c/c.shift(5)-b/b.shift(5)
    gain5=c/c.shift(5)-1
    true_range=pd.concat([h-l,(h-c.shift()).abs(),(l-c.shift()).abs()],axis=1).max(axis=1)/c
    older=true_range.shift(6).rolling(20).mean()
    recent=true_range.shift(1).rolling(5).mean()
    out=pd.DataFrame({'rs20':rs20,'acceleration':rs5-rs20/4,'volume_ratio':v/v.shift().rolling(20).mean(),
        'compression':1-recent/older,'close_strength':(c-l)/(h-l).replace(0,np.nan),
        'gain5':gain5,'turnover20':(c*v).shift().rolling(20).median(), 'close':c},index=sessions)
    out['eligible']=clean&out[list(WEIGHTS)].notna().all(axis=1)&np.isfinite(out[list(WEIGHTS)]).all(axis=1)&out.gain5.le(.08)&out.turnover20.ge(1_000_000)
    # Backward shift is used exclusively for retrospective review labels, never rank inputs.
    future_valid=ok.rolling(HORIZON+1).sum().shift(-HORIZON).eq(HORIZON+1)
    future_jump=c.pct_change(fill_method=None).abs().rolling(HORIZON).max().shift(-HORIZON).le(.25)
    bad=pd.Series([str(x.date()) in frame.attrs.get('quarantine',[]) for x in d.index],index=d.index)
    future_valid &= ~bad.rolling(HORIZON+1).max().shift(-HORIZON).fillna(1).astype(bool)
    out['review_high_gain']=(h.rolling(HORIZON).max().shift(-HORIZON)/c-1).where(future_valid&future_jump)
    return out


def rank_day(day):
    day=day.loc[day.eligible].copy()
    ranks=day[list(WEIGHTS)].rank(pct=True,method='average')
    day['early_composite']=sum(ranks[k]*w for k,w in WEIGHTS.items())
    day['relative_strength']=ranks['rs20'];day['volume_only']=ranks['volume_ratio']
    return day


def outcome(frame,sessions,i):
    """Observation: +8/+10% high from signal close; separate standardized paper-trade test.
    Targets/stop are 10%/5% of next open (not real chart resistance). No forward fill.
    Missing/invalid data means unknown, not win/loss. Conservative stop-first on ambiguity.
    """
    if i+HORIZON>=len(sessions):return None
    d=frame.reindex(sessions[i:i+HORIZON+1]);
    if not valid(d).all() or d.Close.pct_change(fill_method=None).abs().gt(.25).any():return None
    if frame.attrs.get('price_repairs') or any(str(x.date()) in frame.attrs.get('quarantine',[]) for x in d.index):return None
    base=float(d.Close.iloc[0]);future=d.iloc[1:];entry=float(future.Open.iloc[0]);stop=entry*.95;target=entry*1.10
    price=float(future.Close.iloc[-1]);reason='TIME';hit=False
    for bar in future.itertuples():
        if bar.Open<=stop:price=float(bar.Open);reason='GAP_STOP';break
        if bar.Open>=target:price=target;reason='TARGET';hit=True;break
        if bar.Low<=stop:price=stop;reason='STOP_FIRST' if bar.High>=target else 'STOP';break
        if bar.High>=target:price=target;reason='TARGET';hit=True;break
    excursion=float(future.High.max()/base-1)
    def net(cost):return 100*(price*(1-cost)/(entry*(1+cost))-1)
    return {'high_gain_pct':100*excursion,'hit8':excursion>=.08,'hit10':excursion>=.10,'target_hit_before_stop':hit,
            'net_pct':net(.00205),'stress_net_pct':net(.00305),'exit_reason':reason}


def summarize(rows):
    known=[r for r in rows if r['outcome'] is not None];out=[r['outcome'] for r in known];n=len(out)
    return {'signals':len(rows),'observed':n,'unknown':len(rows)-n,'unique_symbols':len({r['symbol'] for r in rows}),
            'hit8_count':sum(o['hit8'] for o in out),'hit10_count':sum(o['hit10'] for o in out),
            'high8_pct':100*sum(o['hit8'] for o in out)/n if n else None,'high10_pct':100*sum(o['hit10'] for o in out)/n if n else None,
            'target_before_stop_pct':100*sum(o['target_hit_before_stop'] for o in out)/n if n else None,
            'positive_net_pct':100*sum(o['net_pct']>0 for o in out)/n if n else None,
            'net_expectancy_pct':float(np.mean([o['net_pct'] for o in out])) if n else None,
            'stress_expectancy_pct':float(np.mean([o['stress_net_pct'] for o in out])) if n else None}


def study(data,benchmark,sessions):
    panels={s:features(d,benchmark,sessions) for s,d in data.items()}
    # Keep all future labels in a separate table, never include them in ranking input.
    reviews_panel=pd.DataFrame({s:d.pop('review_high_gain') for s,d in panels.items()})
    panel=pd.concat(panels,names=['symbol','date']).swaplevel().sort_index()
    records={m:[] for m in METHODS};last={m:{} for m in METHODS};latest=[];reviews=[];eligible_count=0;eval_dates=0
    # Ranking is computed before labels, including names subsequently missing an outcome.
    for i,date in enumerate(sessions):
        day=rank_day(panel.loc[date])
        if i==len(sessions)-1:
            latest=[{'symbol':s,'date':str(date.date()),'score':float(r.early_composite),'classification':'Research Early Watch','entry_authorized':False,
                    **{k:float(r[k]) for k in WEIGHTS}} for s,r in day.sort_values('early_composite',ascending=False,kind='stable').head(TOP).iterrows()]
        if i+HORIZON>=len(sessions) or day.empty:continue
        eval_dates+=1;eligible_count+=len(day)
        labels={}
        for method in METHODS:
            # Stable ticker tie-break and per-symbol cooldown; no outcome lookup for selection.
            ranked=day.sort_index().sort_values(method,ascending=False,kind='stable')
            picks=[s for s in ranked.index if i-last[method].get(s,-COOLDOWN)>=COOLDOWN][:TOP]
            for s in picks:
                if s not in labels:labels[s]=outcome(data[s],sessions,i)
                last[method][s]=i;records[method].append({'date':str(date.date()),'symbol':s,'score':float(ranked.loc[s,method]),'outcome':labels[s]})
        # Cohort of realized >=10% excursions for review, deduplicated later by stock and 20-session window.
        observed=reviews_panel.loc[date,day.index]
        for s,gain in observed[observed.ge(.10)].items():
                reviews.append({'date':str(date.date()),'symbol':s,'gain_pct':float(100*gain),
                    'early_composite_rank_pct':float(day.loc[s,'early_composite']), 'rs20':float(day.loc[s,'rs20']),
                    'volume_ratio':float(day.loc[s,'volume_ratio']),'compression':float(day.loc[s,'compression']),
                    'event_causality':'UNVERIFIED_NO_DATED_DISCLOSURE_INPUT'})
    unique=[];old={};positions={str(d.date()):i for i,d in enumerate(sessions)}
    for row in reviews:
        i=positions[row['date']];s=row['symbol']
        if i-old.get(s,-COOLDOWN)>=COOLDOWN:unique.append(row);old[s]=i
    cutoff='2026-10-21';purge=sessions[sessions<=pd.Timestamp(cutoff)][-HORIZON:];development_end=str(purge[0].date()) if len(purge) else cutoff
    result={m:{'all':summarize(rows),'earlier':summarize([r for r in rows if r['date']<development_end]),'later':summarize([r for r in rows if r['date']>cutoff])} for m,rows in records.items()}
    return {'methods':result,'eligible_symbol_sessions':eligible_count,'evaluation_sessions':eval_dates,'review_count':len(unique),
            'deduplicated_10pct_review_cases':unique,'ranked_latest':latest,'records':records,'split':{'earlier_before':development_end,'later_after':cutoff,'purged_sessions':HORIZON},
            'weights':WEIGHTS,'max_picks_per_day':TOP,'symbol_cooldown_sessions':COOLDOWN,'horizon_sessions':HORIZON,
            'research_only':True,'entry_authorized':False,'independently_validated':False,'lookahead_adjusted_vendor_data':True,
            'notes':['Publicly archived scanner data with current fixed universe, not historical constituents or PIT.','All historical comparisons descriptive; overlapping stocks/dates are not independent trades.','Paper labels use fixed +10/-5% from next open, full 20-session valid data, costs 20.5/30.5 bps each side; not portfolio performance or resistance-based entries.','Missing outcomes counted separately and excluded from measured percentages; no interpolation.','No event causality without time-stamped independent announcements. No production rules changed.']}


def main():
    p=argparse.ArgumentParser();p.add_argument('--snapshot',required=True);p.add_argument('--source-info',required=True);p.add_argument('--output',required=True);a=p.parse_args()
    identity=json.loads(Path(a.source_info).read_text());data,b,cfg,production,source,universe=load_snapshot(a.snapshot,identity)
    sessions,_=session_calendar(pd.Timestamp(production['completed_utc']).to_pydatetime(),cfg);sessions=sessions[sessions<=pd.Timestamp(production['expected_session'])]
    result=study(data,b,sessions)
    from early_watch.events import event_study
    result['event_study']=event_study(json.loads(Path('early_watch/events_seed.json').read_text()),data,b,sessions,source['completed_utc'])
    result.update(source=source,stock_count=len(data),configured_universe=len(universe),source_price_basis='archived adjusted OHLCV, Yahoo Finance',
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),run_id=os.getenv('GITHUB_RUN_ID','local'))
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True);(out/'study.json').write_text(json.dumps(result,allow_nan=False,ensure_ascii=False,indent=2)+'\n')
    (out/'event_study.json').write_text(json.dumps(result['event_study'],ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    pd.DataFrame(result['deduplicated_10pct_review_cases']).to_csv(out/'review_10pct.csv',index=False);pd.DataFrame(result['ranked_latest']).to_csv(out/'research_watch.csv',index=False)
    rows=[{'method':m,'period':period,**metrics} for m,periods in result['methods'].items() for period,metrics in periods.items()];pd.DataFrame(rows).to_csv(out/'comparison.csv',index=False)
    print(pd.DataFrame(rows).to_string(index=False)); print('Source:',source['run_id'],'review_count:',result['review_count'],'stocks:',len(data),'eligible_stock_sessions:',result['eligible_symbol_sessions'])

if __name__=='__main__':main()

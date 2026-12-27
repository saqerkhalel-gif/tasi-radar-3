"""Dated disclosure case study; never infer that a disclosure caused a price move."""
from __future__ import annotations
import json
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import pandas as pd
from early_watch.rank import valid


def event_study(events,data,benchmark,sessions,observed_at):
    rows=[];seen=set()
    now=pd.Timestamp(observed_at)
    for e in events:
        url=urlparse(e['source_url']); params=parse_qs(url.query); symbol=str(e['symbol']); t=pd.Timestamp(e['published_at'])
        if (url.scheme!='https' or url.hostname!='www.saudiexchange.sa' or params.get('cs')!=[symbol] or not params.get('anId') or t.tz is None):
            raise ValueError('INVALID_DATED_OFFICIAL_DISCLOSURE')
        key=(symbol,params['anId'][0]);
        if key in seen:raise ValueError('DUPLICATE_DISCLOSURE')
        seen.add(key)
        if t>now:continue
        local=t.tz_convert('Asia/Riyadh');day=pd.Timestamp(local.date())
        # Classify after the first complete market close following the public announcement.
        if (local.hour,local.minute)>=(15,20):day+=pd.Timedelta(days=1)
        i=sessions.searchsorted(day)
        if i>=len(sessions):continue
        date=sessions[i];frame=data.get(symbol);r={**e,'first_eligible_close':str(date.date()),'prior_signal_proven':False,'causality_proven':False,'entry_authorized':False,'returns':{}}
        if frame is None or frame.attrs.get('price_repairs'):rows.append(r);continue
        for h in (1,5,20):
            if i+h>=len(sessions):continue
            grid=sessions[i:i+h+1];d=frame.reindex(grid);b=benchmark.Close.reindex(grid)
            if not valid(d).all() or b.isna().any() or b.le(0).any() or d.Close.pct_change(fill_method=None).abs().gt(.25).any():continue
            if any(str(x.date()) in frame.attrs.get('quarantine',[]) for x in grid):continue
            ret=100*(d.Close.iloc[-1]/d.Close.iloc[0]-1);relative=ret-100*(b.iloc[-1]/b.iloc[0]-1)
            r['returns'][str(h)]={'close_to_close_pct':float(ret),'tasi_excess_pct_points':float(relative),'max_high_excursion_pct':float(100*(d.High.iloc[1:].max()/d.Close.iloc[0]-1)),'end':str(grid[-1].date())}
        rows.append(r)
    return {'cases':rows,'coverage_claim':False,'automatic_disclosure_feed':False,'retrieval_is_retrospective':True,'causality_proven':False,'entry_authorized':False}

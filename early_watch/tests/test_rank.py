import numpy as np
import pandas as pd
from early_watch.rank import features,rank_day,outcome,HORIZON
from early_watch.events import event_study

def fixture():
    dates=pd.date_range('2026-01-01',periods=80,freq='D'); close=pd.Series(100+np.arange(len(dates))*.1,index=dates)
    d=pd.DataFrame({'Open':close-.3,'High':close+.75,'Low':close-.75,'Close':close,'Volume':50000.},index=dates)
    return d,pd.DataFrame({'Close':100+np.arange(len(dates))*.01},index=dates),dates

def test_feature_prefix_never_sees_future_prices_or_labels():
    d,b,s=fixture(); i=45; before=features(d,b,s);d.loc[s[i+1]:,'Close']*=1.1;after=features(d,b,s)
    pd.testing.assert_series_equal(before.iloc[i].drop('review_high_gain'),after.iloc[i].drop('review_high_gain'))
    short=features(d.loc[:s[i]],b.loc[:s[i]],s[:i+1]);pd.testing.assert_series_equal(after.iloc[i].drop('review_high_gain'),short.iloc[-1].drop('review_high_gain'))

def test_zero_volume_blocks_calendar_window():
    d,b,s=fixture();d.loc[s[30],'Volume']=0; r=features(d,b,s);assert not r.loc[s[50],'eligible'];assert r.loc[s[61],'eligible']

def test_outcome_uses_next_open_stop_first_and_missing_is_unknown():
    d,b,s=fixture();i=35;d.loc[s[i+1],['Open','High','Low','Close']]=[100,112,94,110];label=outcome(d,s,i)
    assert label['exit_reason']=='STOP_FIRST' and label['net_pct']<0 and not label['target_hit_before_stop']
    d.loc[s[i+5],'Volume']=0;assert outcome(d,s,i) is None

def test_empty_ranking_is_safe_and_scores_defined():
    d,b,s=fixture();r=features(d,b,s);empty=rank_day(r.iloc[:1]);assert empty.empty and 'early_composite' in empty

def test_event_after_close_starts_next_session_and_no_causality():
    d,b,s=fixture();e={'symbol':'2380','source_url':'https://www.saudiexchange.sa/test?anId=1&cs=2380','published_at':str(s[35].date())+'T15:30:00+03:00'}
    r=event_study([e],{'2380':d},b,s,'2026-12-27T12:00:00+00:00')['cases'][0]
    assert r['first_eligible_close']==str(s[36].date()) and not r['causality_proven'] and not r['entry_authorized']

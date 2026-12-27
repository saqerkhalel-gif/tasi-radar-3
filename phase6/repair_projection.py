"""Reconcile a stale derived projection to its intact, append-only ledger.
Only safe for an authenticated strict prefix. Never create, delete or rewrite events,
source objects, checkpoints, price evidence or historical reports.
"""
import argparse, copy, hashlib, json, shutil, tempfile
from datetime import datetime, timezone
from pathlib import Path
from phase6.ledger import Ledger, derived, sha
from phase6.report import make_reports


def repair(root, now=None):
    root=Path(root); current=root/'current'; ledger=Ledger(root/'ledger')
    old=json.loads((current/'manifest.json').read_text());old_summary=json.loads((current/'summary.json').read_text())
    prior=old['ledger'];actual=ledger.manifest()
    if prior==actual: return {'status':'ALREADY_MATCHED','event_count':actual['event_count']}
    n=prior['event_count']
    if not 0<n<actual['event_count'] or old_summary['ledger']!=prior:raise ValueError('NOT_AN_AUTHENTICATED_STALE_PROJECTION')
    if ledger.events[n-1]['hash']!=prior['head_hash'] or sha(prior['durable_files'])!=prior['manifest_hash']:raise ValueError('STALE_PROJECTION_PREFIX_INVALID')
    if any(actual['durable_files'].get(k)!=v for k,v in prior['durable_files'].items()):raise ValueError('STALE_PROJECTION_FILE_HASH_INVALID')
    # Verify exact prefix event membership; never accept missing or different prefix files.
    prefix_events={k for k in actual['durable_files'] if k.startswith('events/') and int(Path(k).name.split('_')[0])<=n}
    if prefix_events!={k for k in prior['durable_files'] if k.startswith('events/')}:raise ValueError('STALE_PROJECTION_EVENT_SET_INVALID')
    snapshot=ledger.read_object(old['source_snapshot']);quality=snapshot['quality']
    if quality!=json.loads((current/'DATA_QUALITY.json').read_text()):raise ValueError('SOURCE_QUALITY_MISMATCH')
    if snapshot['source']['run_id']!=old['run']['source_run_id']:raise ValueError('SOURCE_ID_MISMATCH')
    info=copy.deepcopy(old['run']);info['new_prediction_ids']=[]
    receipt={'status':'REBUILT_DERIVED_PROJECTION_ONLY','repaired_utc':(now or datetime.now(timezone.utc)).isoformat(),
        'old_event_count':n,'new_event_count':actual['event_count'],'old_head':prior['head_hash'],'new_head':actual['head_hash'],
        'source_run_id':info['source_run_id'],'source_session':info['source_session'],'new_scan':False,'new_predictions':0,'new_alerts':0,'durable_history_changed':False}
    protocol=json.loads(Path('phase6/protocol.json').read_text())
    with tempfile.TemporaryDirectory() as temp:
        staged=Path(temp); summary=make_reports(ledger,quality,protocol,staged,info)
        summary['projection_repair']=receipt;derived(staged/'current/summary.json',summary)
        derived(staged/'current/manifest.json',{**old,'ledger':actual,'projection_repair':receipt})
        derived(staged/'current/projection_repair_receipt.json',receipt)
        dashboard=staged/'current/DASHBOARD_AR.md'
        with dashboard.open('a') as f:f.write('\nإعادة بناء الإسقاط من السجل المقبول: '+str(n)+' ← '+str(actual['event_count'])+' حدثًا؛ لا مسح جديد ولا إشارات جديدة. تاريخ مصدر البيانات أعلاه لم يتغير.\n')
        # Existing alert delivery files are never replayed or overwritten by a repair.
        for path in (staged/'current').iterdir():
            if path.name=='production_alerts.json':continue
            shutil.copy2(path,current/path.name)
    if Ledger(root/'ledger').manifest()!=actual:raise ValueError('LEDGER_CHANGED_DURING_REPAIR')
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',default='output/phase6');a=p.parse_args();print(json.dumps(repair(a.root)))

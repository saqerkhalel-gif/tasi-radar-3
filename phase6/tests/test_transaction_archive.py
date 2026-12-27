from pathlib import Path
import json
import pytest
from phase6.ledger import Ledger, derived
from phase6 import pipeline

NOW='2026-12-27T16:00:00+00:00'


def test_staged_archive_preserves_exact_bytes_and_new_manifest(tmp_path,monkeypatch):
    target=tmp_path/'accepted'; archive=target/'history/old'
    archive.mkdir(parents=True)
    pretty=b'{\n  "noncanonical": 1\n}\n'
    (archive/'recovery_diagnostics.json').write_bytes(pretty)
    (archive/'report.csv').write_bytes(b'col\r\nold\r\n')
    Ledger(target/'ledger').append('original','TEST',{},NOW)
    def staged_run(snapshot,identity,staged,*args):
        ledger=Ledger(staged/'ledger');ledger.append('new','TEST',{},NOW)
        derived(staged/'current/manifest.json',{'ledger':ledger.manifest()})
        return 'complete'
    monkeypatch.setattr(pipeline,'_run',staged_run)
    assert pipeline.run('unused',{},target)=='complete'
    assert (archive/'recovery_diagnostics.json').read_bytes()==pretty
    assert (archive/'report.csv').read_bytes()==b'col\r\nold\r\n'
    assert json.loads((target/'current/manifest.json').read_text())['ledger']==Ledger(target/'ledger').manifest()


@pytest.mark.parametrize('operation',['edit','delete'])
def test_changed_or_deleted_archive_cannot_install_any_projection(tmp_path,monkeypatch,operation):
    target=tmp_path/'accepted'; archive=target/'history/old/report.csv';archive.parent.mkdir(parents=True)
    archive.write_bytes(b'old');Ledger(target/'ledger').append('original','TEST',{},NOW)
    derived(target/'current/manifest.json',{'old':True})
    before={p.relative_to(target):p.read_bytes() for p in target.rglob('*') if p.is_file() and not p.name.startswith('.')}
    def staged_run(snapshot,identity,staged,*args):
        path=staged/'history/old/report.csv'
        path.unlink() if operation=='delete' else path.write_bytes(b'changed')
        Ledger(staged/'ledger').append('new','TEST',{},NOW)
        derived(staged/'current/manifest.json',{'old':False})
    monkeypatch.setattr(pipeline,'_run',staged_run)
    with pytest.raises(ValueError,match='DURABLE_EDIT_OR_DELETION'):pipeline.run('unused',{},target)
    assert before=={p.relative_to(target):p.read_bytes() for p in target.rglob('*') if p.is_file() and not p.name.startswith('.')}

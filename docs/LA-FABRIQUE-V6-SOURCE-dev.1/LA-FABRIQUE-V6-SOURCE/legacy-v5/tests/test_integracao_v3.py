import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'clickup_maestri_intake.py'
ACK = ROOT / 'scripts' / 'lf_maestro_ack.py'
spec = importlib.util.spec_from_file_location('lf_intake', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def task(task_id='T1', name='Implementar API', status='EM PROGRESSO', desc='## PRD\nFaça X.\n## Critérios de aceite\nRetorna 200.'):
    return {'id': task_id, 'name': name, 'status': {'status': status},
            'assignees': [{'id': '123'}], 'markdown_description': desc,
            'url': f'https://app.clickup.com/t/{task_id}', 'priority': {'priority': 'high'},
            'list': {'name': 'Backlog', 'id': 'LIST1'}}


class Integration(unittest.TestCase):
    def _fixture(self, directory, name, tasks):
        f = Path(directory) / name
        f.write_text(json.dumps({'assignee_id': '123', 'tasks': tasks}, ensure_ascii=False), encoding='utf-8')
        return f

    def _sync(self, out, fixture, dry=False):
        args = [sys.executable, str(SCRIPT), '--team-id', '90132843215', '--out', str(out), '--fixture', str(fixture)]
        if dry: args.append('--dry-run')
        p = subprocess.run(args, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout.split('OUTPUT:')[0])

    def _ack(self, out, tid, hash_value, kind, disposition):
        p = subprocess.run([sys.executable, str(ACK), '--out', str(out), '--task-id', tid,
                            '--hash', hash_value, '--kind', kind, '--disposition', disposition],
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        return json.loads(p.stdout)

    def test_repeated_sync_same_id_and_ack(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d); out=p/'state'; fixture=self._fixture(p, 'a.json', [task()])
            first = self._sync(out, fixture)
            self.assertEqual(first['new_ids'], ['T1'])
            manifest = json.loads((out/'manifest.json').read_text())
            digest=manifest['tasks']['T1']['content_sha256']
            self._ack(out, 'T1', digest, 'REVISION', 'READY_FOR_GATE')
            again=self._sync(out, fixture)
            self.assertEqual(again['new_ids'], [])
            self.assertEqual(json.loads((out/'maestro-pending.json').read_text())['pending_count'], 0)
            self.assertEqual((out/'ISSUES-ATIVAS.md').read_text().count('(`T1`)'),1)
            self.assertIn('Nenhuma revisão', (out/'MAESTRO-INBOX.md').read_text())

    def test_change_updates_and_does_not_duplicate(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);out=p/'state'; a=self._fixture(p,'a.json',[task()]);self._sync(out,a)
            b=self._fixture(p,'b.json',[task(name='API Atualizada',desc='## PRD\nNova versão.\n## Critérios de aceite\n201.')])
            result=self._sync(out,b)
            self.assertEqual(result['updated_ids'],['T1'])
            self.assertIn('Nova versão', (out/'issues/T1/PRD.md').read_text())
            self.assertEqual((out/'ISSUES-ATIVAS.md').read_text().count('(`T1`)'),1)

    def test_left_scope_event_ack_and_reentry(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);out=p/'state';a=self._fixture(p,'a.json',[task()]);self._sync(out,a)
            original_digest=json.loads((out/'manifest.json').read_text())['tasks']['T1']['content_sha256']
            self._ack(out,'T1',original_digest,'REVISION','READY_FOR_GATE')
            b=self._fixture(p,'b.json',[task(status='CONCLUÍDO')]);self._sync(out,b)
            pending=json.loads((out/'maestro-pending.json').read_text())
            self.assertEqual(pending['pending_count'],1)
            self.assertEqual(pending['pending'][0]['kind'],'LEFT_SCOPE')
            self.assertIn('SAIU DO FILTRO',(out/'MAESTRO-INBOX.md').read_text())
            departure=pending['pending'][0]['content_sha256']
            self._ack(out,'T1',departure,'LEFT_SCOPE','LEFT_SCOPE_REVIEWED')
            self.assertEqual(json.loads((out/'maestro-pending.json').read_text())['pending_count'],0)
            self._sync(out,a)
            new_pending=json.loads((out/'maestro-pending.json').read_text())
            self.assertEqual(new_pending['pending_count'],1)
            self.assertEqual(new_pending['pending'][0]['content_sha256'], original_digest)

    def test_dry_run_has_no_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);out=p/'state';a=self._fixture(p,'a.json',[task()])
            r=self._sync(out,a,True)
            self.assertTrue(r['dry_run'])
            self.assertFalse((out/'manifest.json').exists())

    def test_doc_url_patterns(self):
        x=mod.find_docs('PRD: https://app.clickup.com/90132843215/v/dc/abcDEF e https://app.clickup.com/90132843215/docs/abcDEF', '90132843215')
        self.assertEqual(list(x),['abcDEF'])
        y=mod.find_docs('https://app.clickup.com/1/docs/bad', '90132843215')
        self.assertFalse(y)

if __name__=='__main__': unittest.main()

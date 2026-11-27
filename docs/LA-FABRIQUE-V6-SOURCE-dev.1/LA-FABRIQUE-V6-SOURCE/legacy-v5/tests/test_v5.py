from __future__ import annotations
import json, os, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
SCRIPTS=HERE/'scripts'

class V5Test(unittest.TestCase):
    def test_11_active_skills_no_legacy_worker_name(self):
        skills=list((HERE/'skills'/'ativas').glob('*/SKILL.md'))
        self.assertEqual(len(skills),11)
        for p in (HERE/'skills'/'ativas').rglob('*.md'):
            self.assertNotIn('sentinela',p.read_text(encoding='utf-8').lower(),p)

    def test_telemetry_error_and_benchmark_files(self):
        with tempfile.TemporaryDirectory() as d:
            obs=Path(d)/'observabilidade'
            def call(*args):
                return subprocess.run([sys.executable,str(SCRIPTS/'lf_telemetry.py'),'--out',str(obs),*args],check=True,capture_output=True,text=True).stdout.strip()
            rid=call('start','--agent','LF-Backend','--stage','TESTES','--task-id','T-21','--provider','Claude-Code')
            call('event','--agent','LF-Backend','--stage','TESTES','--task-id','T-21','--run-id',rid,'--level','ERROR','--message','Falha HTTP Authorization: Bearer ABCD1234','--exit-code','1','--hypothesis','Rede instável')
            call('finish','--run-id',rid,'--outcome','FAILED')
            call('report')
            text=(obs/'erros.jsonl').read_text(encoding='utf-8')
            self.assertNotIn('ABCD1234',text)
            self.assertIn('[REDACTED]',text)
            self.assertIn('LF-Backend',text)
            for fn in ['ERROS-DA-FABRICA.md','BENCHMARK-DA-FABRICA.md','custos-agentes.csv','metricas-execucoes.jsonl','melhorias/MELHORIAS-PENDENTES.md']:
                self.assertTrue((obs/fn).exists(),fn)
            benchmark=(obs/'BENCHMARK-DA-FABRICA.md').read_text(encoding='utf-8')
            self.assertIn('N/D',benchmark)

    def test_note_registry_no_duplicate_registration(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);intake=root/'intake';intake.mkdir()
            (intake/'manifest.json').write_text(json.dumps({'tasks':{'T-1':{'note_file':'issues/T-1/MAESTRI-NOTA.md'}}}),encoding='utf-8')
            reg=root/'map.json'
            base=[sys.executable,str(SCRIPTS/'lf_note_registry.py'),'--intake',str(intake),'--registry',str(reg)]
            r=subprocess.run(base+['pending'],capture_output=True,text=True,check=True)
            self.assertIn('T-1',r.stdout)
            subprocess.run(base+['register','--task-id','T-1','--note-id','node-a'],check=True,capture_output=True)
            subprocess.run(base+['register','--task-id','T-1','--note-id','node-a'],check=True,capture_output=True)
            r=subprocess.run(base+['pending'],capture_output=True,text=True,check=True)
            self.assertIn('"count": 0',r.stdout)
            r=subprocess.run(base+['register','--task-id','T-1','--note-id','node-b'],capture_output=True,text=True)
            self.assertNotEqual(r.returncode,0)

    def test_exec_wrapper_logs_exit_code_and_files(self):
        with tempfile.TemporaryDirectory() as d:
            code='import sys; sys.stderr.write("mensagem de teste\\n"); sys.exit(7)'
            # execute from an isolated cwd so telemetry uses its default output dir
            cp=subprocess.run([sys.executable,str(SCRIPTS/'lf_exec.py'),'--agent','LF-BE','--stage','TESTE','--task-id','T-2','--',sys.executable,'-c',code],cwd=d,text=True,capture_output=True)
            self.assertEqual(cp.returncode,7)
            obs=Path(d)/'.lefabrique/observabilidade'
            self.assertTrue((obs/'erros.jsonl').exists())
            events=[json.loads(x) for x in (obs/'erros.jsonl').read_text().splitlines()]
            self.assertTrue(any(e.get('exit_code')==7 for e in events))
            self.assertTrue(list((obs/'raw').glob('*.stderr.txt')))

if __name__=='__main__':unittest.main()

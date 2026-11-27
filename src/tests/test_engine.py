"""Offline integration: uses only temporary local Git repositories and fixture intake."""
import json,os,subprocess,sys,tempfile,unittest,pathlib,sqlite3,concurrent.futures
ROOT=pathlib.Path(__file__).resolve().parents[1]
LF=ROOT/'bin'/('lf.exe' if os.name=='nt' else 'lf')

def run(args,cwd=None,env=None,check=True):
    p=subprocess.run([str(x) for x in args],cwd=cwd,env=env,text=True,encoding='utf-8',capture_output=True,timeout=60)
    if check and p.returncode: raise AssertionError(f'{args}: {p.returncode}: {p.stdout}\n{p.stderr}')
    return p
class EngineTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=pathlib.Path(self.tmp.name); self.home=self.root/'home'; self.repo=self.root/'repo'; self.repo.mkdir(); self.env={**os.environ,'LF_HOME':str(self.home),'LF_PACKAGE':str(ROOT)}
        self.git('init','-b','main'); self.git('config','user.email','offline@example.invalid'); self.git('config','user.name','Offline test'); (self.repo/'app.txt').write_text('old\n'); (self.repo/'other.txt').write_text('old\n'); self.git('add','.'); self.git('commit','-m','base'); self.base=self.git('rev-parse','HEAD').stdout.strip()
        self.lf('project','init'); self.cfgpath=self.home/'projects'/'intranet'/'project.json'; self.cfg=json.loads(self.cfgpath.read_text()); self.cfg['python']=sys.executable; self.cfg['intake']['assignee_id']='123'; self.cfg['repositories']={'app':{'path':str(self.repo),'base_branch':'main','remote':'','github':''}}; self.cfg['test_suites']={'unit':{'repo':'app','argv':[sys.executable,'-c','from pathlib import Path; assert Path("app.txt").read_text().strip()=="new"'],'timeout_seconds':20,'verified_local_safe':True},'unit-be':{'repo':'app','argv':[sys.executable,'-c','from pathlib import Path; assert Path("other.txt").read_text().strip()=="new"'],'timeout_seconds':20,'verified_local_safe':True}}; self.cfgpath.write_text(json.dumps(self.cfg)); self.fixture=self.root/'fixture.json'; self.write_fixture()
    def tearDown(self): self.tmp.cleanup()
    def git(self,*args,cwd=None,check=True):return run(['git',*args],cwd=cwd or self.repo,check=check)
    def lf(self,*args,check=True):return run([LF,*args,'--project','intranet'],env=self.env,check=check)
    def write_fixture(self,description='# PRD: mudança\nCA-01 alterar valor',priority='2',items=True):
        self.fixture.write_text(json.dumps({'tasks':[{'id':'abc123','name':'Título externo','status':{'status':'EM PROGRESSO'},'assignees':[{'id':123}],'priority':{'id':priority,'priority':'high'},'description':description,'date_created':'1000'}] if items else []},ensure_ascii=False),encoding='utf-8')
    def sync(self):return self.lf('sync','--fixture',self.fixture)
    def issue(self):return json.loads(self.lf('inspect','--issue','abc123').stdout)
    def start_plan(self):self.sync();return json.loads(self.lf('next').stdout)
    def plan(self,dispatch,tasks=None):
        i=self.issue(); p={'schema_version':1,'issue_id':'abc123','revision':i['revision'],'source_hash':i['source_hash'],'risk':'R1','summary':'Alterar valor','tasks':tasks or [{'id':'FE-01','track':'frontend','repo':'app','objective':'Alterar','dependencies':[],'paths':['app.txt'],'resources':[],'tests':['unit'],'acceptance':['CA-01']}],'acceptance':[{'id':'CA-01','description':'Alterar valor','verification':'unit'}],'base_shas':{'app':self.base},'out_of_scope':[],'blockers':[]}; res={'run_id':dispatch['run_id'],'outcome':'SUCCESS','plan':p,'reason':''}; path=pathlib.Path(dispatch['result']); path.write_text(json.dumps(res));return path,res
    def approve_fixture_batch(self):
        preview=json.loads(self.lf("preview-batch").stdout)
        subprocess.run([str(LF),"approve-batch","--project","intranet"],env=self.env,
                       input="APROVAR "+preview["digest"]+"\n",text=True,
                       capture_output=True,check=True,timeout=30)
    def accept_plan(self):d=self.start_plan();p,_=self.plan(d);self.lf('accept-plan','--issue','abc123','--run',d['run_id'],'--file',p);self.approve_fixture_batch();return d
    def test_full_local_slice(self):
        self.accept_plan();self.assertEqual(self.issue()['state'],'READY'); d=json.loads(self.lf('next-task','--issue','abc123','--task','FE-01').stdout); w=pathlib.Path(d['worktree']);self.assertEqual(w.name,'abc123'); (w/'app.txt').write_text('new\n');self.git('add','app.txt',cwd=w);self.git('commit','-m','feat: alter',cwd=w);head=self.git('rev-parse','HEAD',cwd=w).stdout.strip();p=pathlib.Path(d['result']);p.write_text(json.dumps({'run_id':d['run_id'],'issue_id':'abc123','revision':1,'task_id':'FE-01','outcome':'SUCCESS','commit_sha':head,'reason':''}));self.lf('accept-task','--issue','abc123','--run',d['run_id'],'--file',p);self.assertEqual(self.issue()['state'],'VALIDATING');ev=list((self.home/'projects'/'intranet'/'issues'/'abc123'/'rev-1'/'validation').glob('*.json'));self.assertEqual(len(ev),1);self.assertEqual(json.loads(ev[0].read_text())['outcome'],'PASS'); self.assertEqual(self.git('rev-parse','HEAD').stdout.strip(),self.base);self.assertEqual((self.repo/'app.txt').read_text(),'old\n');self.lf('backup')
    def test_review_and_integrate_fixture(self):
        import struct, zlib
        self.test_full_local_slice()
        def command(name, *args, check=True):
            return self.lf(name, "--issue", "abc123", *args, check=check)
        self.assertNotEqual(command("integrate", "--repo", "app", check=False).returncode, 0)
        review = json.loads(command("start-review", "--repo", "app", "--track", "frontend").stdout)
        dispatch = pathlib.Path(review["dispatch"])
        binding = json.loads(dispatch.read_text())
        payload = dict(binding, outcome="PASS", findings="fixture offline", checks={"CA-01":"fixture"}, browser="chrome-devtools-mcp")
        pathlib.Path(review["result"]).write_text(json.dumps(payload))
        self.assertNotEqual(command("accept-review", "--run", review["run_id"], check=False).returncode, 0)
        # Synthetic image exercises the file validator only.
        def chunk(kind, data):
            return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data))
        png = bytes.fromhex("89504e470d0a1a0a")+chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,0,0,0,0))+chunk(b"IDAT",zlib.compress(bytes(2)))+chunk(b"IEND",b"")
        (dispatch.parent/"screenshot.png").write_bytes(png)
        command("accept-review", "--run", review["run_id"])
        report=json.loads(command("integrate","--repo","app").stdout)
        self.assertEqual(report["head"],binding["sha"])
        self.assertEqual(report["tests"][0]["outcome"],"PASS")
        self.assertEqual(self.git("rev-parse","HEAD").stdout.strip(), self.base)
    def test_duplicate_metadata_and_content_revision(self):
        self.sync();self.sync();self.assertEqual(self.issue()['revision'],1);self.write_fixture(priority='1');self.sync();self.assertEqual(self.issue()['revision'],1);self.assertEqual(self.issue()['priority'],1);self.write_fixture(description='# PRD: nova\nCA-01 novo');self.sync();self.assertEqual(self.issue()['revision'],2);self.assertEqual(self.issue()['state'],'IMPORTED');self.assertIn('PRD',self.issue()['source']['prd'])
    def test_stale_plan_rejected(self):
        d=self.start_plan();p,_=self.plan(d);self.write_fixture(description='Mudança material');self.sync();r=self.lf('accept-plan','--issue','abc123','--run',d['run_id'],'--file',p,check=False);self.assertNotEqual(r.returncode,0);self.assertEqual(self.issue()['state'],'RECONCILE_REQUIRED')
    def test_missing_not_deleted(self):
        self.sync();self.write_fixture(items=False);self.sync();i=self.issue();self.assertEqual(i['eligible'],0);self.assertIn('GET direto',i['reason']);self.assertEqual(self.lf('next',check=False).returncode,1)
    def test_cycle_and_path_forbidden(self):
        d=self.start_plan();p,r=self.plan(d);r['plan']['tasks'][0]['dependencies']=['FE-01'];p.write_text(json.dumps(r));self.assertNotEqual(self.lf('accept-plan','--issue','abc123','--run',d['run_id'],'--file',p,check=False).returncode,0);self.assertEqual(self.issue()['state'],'BLOCKED');self.lf('retry','--issue','abc123');d=json.loads(self.lf('next').stdout);p,r=self.plan(d);r['plan']['tasks'][0]['paths']=['.github/workflows/ci.yml'];p.write_text(json.dumps(r));self.assertNotEqual(self.lf('accept-plan','--issue','abc123','--run',d['run_id'],'--file',p,check=False).returncode,0)
    def test_no_live_dispatch_default_and_pause(self):
        self.sync();self.assertNotEqual(self.lf('run',check=False).returncode,0);self.lf('pause');self.assertNotEqual(self.lf('next',check=False).returncode,0);self.lf('resume');self.lf('next')
    def test_out_of_scope_commit_blocked(self):
        self.accept_plan();d=json.loads(self.lf('next-task','--issue','abc123','--task','FE-01').stdout);w=pathlib.Path(d['worktree']);(w/'other.txt').write_text('not allowed');self.git('add','other.txt',cwd=w);self.git('commit','-m','bad',cwd=w);self.assertNotEqual(self.lf('git-check','--issue','abc123','--repo','app','--track','frontend',check=False).returncode,0)
    def test_failed_test_blocks(self):
        self.accept_plan();d=json.loads(self.lf('next-task','--issue','abc123','--task','FE-01').stdout);w=pathlib.Path(d['worktree']);(w/'app.txt').write_text('wrong\n');self.git('add','app.txt',cwd=w);self.git('commit','-m','bad',cwd=w);h=self.git('rev-parse','HEAD',cwd=w).stdout.strip();p=pathlib.Path(d['result']);p.write_text(json.dumps({'run_id':d['run_id'],'issue_id':'abc123','revision':1,'task_id':'FE-01','outcome':'SUCCESS','commit_sha':h,'reason':''}));self.assertNotEqual(self.lf('accept-task','--issue','abc123','--run',d['run_id'],'--file',p,check=False).returncode,0);self.assertEqual(self.issue()['state'],'BLOCKED')
    def test_parallel_roles_and_dependency(self):
        d=self.start_plan();tasks=[{'id':'FE-01','track':'frontend','repo':'app','objective':'FE','dependencies':[],'paths':['app.txt'],'resources':[],'tests':['unit'],'acceptance':['CA-01']},{'id':'BE-01','track':'backend','repo':'app','objective':'BE','dependencies':[],'paths':['other.txt'],'resources':[],'tests':['unit-be'],'acceptance':['CA-01']}];p,_=self.plan(d,tasks);self.lf('accept-plan','--issue','abc123','--run',d['run_id'],'--file',p);self.approve_fixture_batch();fe=json.loads(self.lf('next-task','--issue','abc123','--task','FE-01').stdout);be=json.loads(self.lf('next-task','--issue','abc123','--task','BE-01').stdout);self.assertNotEqual(fe['worktree'],be['worktree']);self.assertEqual(len([j for j in self.issue()['jobs'] if j['state']=='RUNNING']),2);self.assertNotEqual(self.lf('next-task','--issue','abc123','--task','FE-01',check=False).returncode,0)
    def test_jira_adf(self):
        self.cfg['intake']={'provider':'jira','site':'https://example.atlassian.net','jql':'status = "In Progress"'};self.cfgpath.write_text(json.dumps(self.cfg));self.fixture.write_text(json.dumps({'issues':[{'id':'1001','key':'CRM-1','fields':{'summary':'Teste','description':{'type':'doc','content':[{'type':'paragraph','content':[{'type':'text','text':'CA-01 testar'}]}]},'status':{'name':'In Progress'},'priority':{'name':'High'}}}]}));self.sync();i=json.loads(self.lf('inspect','--issue','1001').stdout);self.assertEqual(i['source']['external_key'],'CRM-1');self.assertIn('CA-01',i['source']['description']);self.assertEqual(i['source']['raw_document']['type'],'doc')
if __name__=='__main__':unittest.main()

"""SQLite transaction bridge. Internal protocol; invoke through lf, not from agents."""
import sys,json,sqlite3,hashlib,datetime,re,pathlib,os,uuid

from local_db import checked_database

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def enc(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x): return hashlib.sha256(enc(x).encode()).hexdigest()
def ident(x):
    if not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,100}',x): raise ValueError('Identificador inválido')
    return x

def require_approval(con, row):
    if not row["plan"]:
        raise ValueError("Contrato ausente")
    expected = {"issue": row["id"], "revision": row["revision"], "source": row["source_hash"], "contract": digest(json.loads(row["plan"]))}
    approved = con.execute("SELECT 1 FROM events WHERE issue_id=? AND kind='HUMAN_CONTRACT_APPROVAL' AND payload=? LIMIT 1", (row["id"], enc(expected))).fetchone()
    if not approved:
        raise ValueError("Autorização humana pendente para o contrato vigente")


def main():
    db,op=sys.argv[1:3]; db=checked_database(db); data=json.load(sys.stdin); db.parent.mkdir(parents=True,exist_ok=True)
    con=sqlite3.connect(db,timeout=15)
    try:
        return dispatch(con, op, data)
    finally:
        con.close()

def dispatch(con, op, data):
    con.row_factory=sqlite3.Row
    con.execute('PRAGMA journal_mode=WAL'); con.execute('PRAGMA foreign_keys=ON'); con.execute('PRAGMA busy_timeout=15000')
    con.executescript('''CREATE TABLE IF NOT EXISTS issues(id TEXT PRIMARY KEY,source_hash TEXT NOT NULL,metadata_hash TEXT NOT NULL,revision INTEGER NOT NULL,state TEXT NOT NULL,eligible INTEGER NOT NULL,priority INTEGER NOT NULL,created TEXT NOT NULL,source TEXT NOT NULL,plan TEXT,reason TEXT NOT NULL DEFAULT '');
    CREATE TABLE IF NOT EXISTS revisions(issue_id TEXT NOT NULL,revision INTEGER NOT NULL,source_hash TEXT NOT NULL,source TEXT NOT NULL,PRIMARY KEY(issue_id,revision));
    CREATE TABLE IF NOT EXISTS jobs(run_id TEXT PRIMARY KEY,issue_id TEXT NOT NULL,revision INTEGER NOT NULL,role TEXT NOT NULL,stage TEXT NOT NULL,state TEXT NOT NULL,started TEXT NOT NULL,finished TEXT, result TEXT, FOREIGN KEY(issue_id) REFERENCES issues(id));
    CREATE UNIQUE INDEX IF NOT EXISTS active_role ON jobs(role) WHERE state='RUNNING';
    DROP INDEX IF EXISTS active_issue;
    CREATE TABLE IF NOT EXISTS tasks(issue_id TEXT NOT NULL,revision INTEGER NOT NULL,task_id TEXT NOT NULL,track TEXT NOT NULL,repo TEXT NOT NULL,state TEXT NOT NULL,definition TEXT NOT NULL,commit_sha TEXT,PRIMARY KEY(issue_id,revision,task_id));
    CREATE TABLE IF NOT EXISTS task_runs(run_id TEXT PRIMARY KEY,issue_id TEXT NOT NULL,revision INTEGER NOT NULL,task_id TEXT NOT NULL, FOREIGN KEY(run_id) REFERENCES jobs(run_id));
    CREATE UNIQUE INDEX IF NOT EXISTS active_plan ON jobs(issue_id) WHERE state='RUNNING' AND stage='plan';
    CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,at TEXT NOT NULL,issue_id TEXT,kind TEXT NOT NULL,payload TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS control(key TEXT PRIMARY KEY,value TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS resources(name TEXT PRIMARY KEY,run_id TEXT NOT NULL, FOREIGN KEY(run_id) REFERENCES jobs(run_id));''')
    def event(kind,id,payload): con.execute('INSERT INTO events(at,issue_id,kind,payload) VALUES(?,?,?,?)',(now(),id,kind,enc(payload)))
    def issue(id):
        row=con.execute('SELECT * FROM issues WHERE id=?',(ident(id),)).fetchone()
        if not row: raise ValueError('Issue inexistente')
        return row
    def rowdict(row):
        d=dict(row)
        for key in ('source','plan','result','payload'):
            if key in d and d[key] is not None: d[key]=json.loads(d[key])
        return d
    with con:
        con.execute('BEGIN IMMEDIATE')
        if op=='sync':
            items=data['issues']; seen=set(); changes=[]
            identity=enc(data['identity']); prior=con.execute("SELECT value FROM control WHERE key='source_identity'").fetchone()
            if prior and prior['value']!=identity: raise ValueError('Origem/fixture mudou: use outro projeto; não misturar identidades')
            if not prior: con.execute("INSERT INTO control VALUES('source_identity',?)",(identity,))
            for s in items:
                id=ident(s['id'])
                if id in seen: raise ValueError('Duplicidade na coleta')
                seen.add(id); h=digest({k:s.get(k) for k in ('title','description','prd','raw_document')}); m=digest({k:s.get(k) for k in ('priority','status','assignee','due','eligible')}); old=con.execute('SELECT * FROM issues WHERE id=?',(id,)).fetchone(); p=s.get('priority',4); eligible=int(s.get('eligible',True))
                if not isinstance(p,int) or not 1<=p<=5: raise ValueError('Prioridade inválida')
                if s.get('document_access_incomplete') and old:
                    con.execute('UPDATE issues SET eligible=0,reason=? WHERE id=?',('Documento vinculado inacessível: snapshot anterior preservado',id)); event('DOCUMENT_UNAVAILABLE',id,{}); changes.append([id,'DOCUMENT_UNAVAILABLE']); continue
                if s.get('document_access_incomplete'): eligible=0
                if not old:
                    rev=1; state='IMPORTED' if eligible else 'PAUSED'; con.execute('INSERT INTO issues(id,source_hash,metadata_hash,revision,state,eligible,priority,created,source) VALUES(?,?,?,?,?,?,?,?,?)',(id,h,m,rev,state,eligible,p,s.get('created') or now(),enc(s))); con.execute('INSERT INTO revisions VALUES(?,?,?,?)',(id,rev,h,enc(s))); event('IMPORTED',id,{'revision':rev}); changes.append([id,'IMPORTED'])
                elif old['source_hash']!=h:
                    rev=old['revision']+1; active=con.execute("SELECT 1 FROM jobs WHERE issue_id=? AND state='RUNNING'",(id,)).fetchone(); state='RECONCILE_REQUIRED' if active or old['state'] not in ('IMPORTED','PLANNING','READY','PAUSED') else ('IMPORTED' if eligible else 'PAUSED'); con.execute('UPDATE issues SET source_hash=?,metadata_hash=?,revision=?,state=?,eligible=?,priority=?,source=?,plan=NULL,reason=? WHERE id=?',(h,m,rev,state,eligible,p,enc(s),'Revisão supersedida',id)); con.execute('INSERT INTO revisions VALUES(?,?,?,?)',(id,rev,h,enc(s))); event('SUPERSEDED',id,{'revision':rev,'previous':old['revision']}); changes.append([id,'SUPERSEDED'])
                else:
                    state=old['state']; reason=old['reason']
                    if not eligible and state in ('IMPORTED','READY','PLANNING'): state='PAUSED'; reason='Fora do filtro confirmado'
                    elif eligible and not old['eligible'] and state=='PAUSED': state='RECONCILE_REQUIRED'; reason='Reentrada: reconciliar antes de retomar'
                    con.execute('UPDATE issues SET metadata_hash=?,eligible=?,priority=?,source=?,state=?,reason=? WHERE id=?',(m,eligible,p,enc(s),state,reason,id))
                    if m!=old['metadata_hash']: event('METADATA_CHANGED',id,{'eligible':bool(eligible)}); changes.append([id,'METADATA_CHANGED'])
            # Absence is not a confirmed removal. Keep state, disable dispatch until direct reconciliation.
            if data.get('complete'):
                for r in con.execute('SELECT id,state FROM issues WHERE eligible=1').fetchall():
                    if r['id'] not in seen:
                        con.execute('UPDATE issues SET eligible=0,reason=? WHERE id=?',('Ausência na consulta: GET direto necessário',r['id'])); event('MISSING_UNCONFIRMED',r['id'],{}); changes.append([r['id'],'MISSING_UNCONFIRMED'])
            out={'changes':changes,'count':len(items)}
        elif op == 'approval-preview':
            rows = con.execute("SELECT id, revision, source_hash, plan FROM issues WHERE state='READY' AND eligible=1 ORDER BY id").fetchall()
            out = [{"issue": row["id"], "revision": row["revision"], "source": row["source_hash"], "contract": digest(json.loads(row["plan"]))} for row in rows]
            out = {'items': out, 'digest': digest(out)}
        elif op == 'approve-batch':
            items = data["items"]
            if not items or digest(items) != data["digest"]:
                raise ValueError("Lote alterado ou vazio")
            for item in items:
                current = issue(item["issue"])
                if current["state"] != "READY" or not current["eligible"] or current["revision"] != item["revision"] or current["source_hash"] != item["source"] or digest(json.loads(current["plan"])) != item["contract"]:
                    raise ValueError("Contrato mudou. Confira o lote novamente.")
                event("HUMAN_CONTRACT_APPROVAL", current["id"], item)
            out = {"approved": len(items)}
        elif op == "verify-approval":
            current = issue(data["id"])
            require_approval(con, current)
            out = {"approved": True}
        elif op=='list': out=[rowdict(r) for r in con.execute('SELECT * FROM issues ORDER BY priority,created,id')]
        elif op=='inspect':
            r=issue(data['id']); out=rowdict(r); out['tasks']=[{**dict(x),'definition':json.loads(x['definition'])} for x in con.execute('SELECT * FROM tasks WHERE issue_id=? AND revision=? ORDER BY task_id',(r['id'],r['revision']))]; out['jobs']=[rowdict(x) for x in con.execute('SELECT * FROM jobs WHERE issue_id=? ORDER BY started',(r['id'],))]; out['events']=[rowdict(x) for x in con.execute('SELECT * FROM events WHERE issue_id=? ORDER BY seq',(r['id'],))]
        elif op=='claim':
            r=issue(data['id']); role=ident(data['role']); stage=ident(data['stage']); expected=data['expected']; target=data['target']; run=ident(data['run_id']); names=data.get('resources',[])
            if con.execute("SELECT 1 FROM control WHERE key='paused' AND value='true'").fetchone(): raise ValueError('Engine pausado')
            if r['state']!=expected or not r['eligible'] or r['revision']!=data['revision']: raise ValueError('Estado/revisão/elegibilidade mudou')
            if (stage,role,expected,target) not in [('plan','tech-lead','IMPORTED','PLANNING')]: raise ValueError('Transição não implementada')
            con.execute('INSERT INTO jobs(run_id,issue_id,revision,role,stage,state,started) VALUES(?,?,?,?,?,?,?)',(run,r['id'],r['revision'],role,stage,'RUNNING',now()))
            for name in sorted(set(names)): con.execute('INSERT INTO resources VALUES(?,?)',(name,run))
            con.execute('UPDATE issues SET state=?,reason=? WHERE id=?',(target,'',r['id'])); event('CLAIMED',r['id'],{'run_id':run,'role':role,'stage':stage}); out={'run_id':run}
        elif op=='finish':
            run=ident(data['run_id']); j=con.execute('SELECT * FROM jobs WHERE run_id=?',(run,)).fetchone()
            if not j or j['state']!='RUNNING': raise ValueError('Tentativa não está ativa')
            r=issue(j['issue_id']); stale=r['revision']!=j['revision'] or not r['eligible']; result=data.get('result',{}); success=bool(data.get('success')) and not stale; reason=data.get('reason',''); state='RECONCILE_REQUIRED' if stale else 'BLOCKED'; plan=None
            if success and j['stage']=='plan':
                state='READY'; plan=enc(result['plan'])
                for t in result['plan']['tasks']:
                    con.execute('INSERT INTO tasks(issue_id,revision,task_id,track,repo,state,definition) VALUES(?,?,?,?,?,?,?)',(r['id'],r['revision'],t['id'],t['track'],t['repo'],'READY',enc(t)))
            elif success: raise ValueError('Etapa inválida')
            con.execute('UPDATE jobs SET state=?,finished=?,result=? WHERE run_id=?',('SUCCEEDED' if success else ('SUPERSEDED' if stale else 'FAILED'),now(),enc(result),run)); con.execute('DELETE FROM resources WHERE run_id=?',(run,)); con.execute('UPDATE issues SET state=?,reason=?,plan=COALESCE(?,plan) WHERE id=?',(state,reason,plan,r['id'])); event('FINISHED',r['id'],{'run_id':run,'state':state,'reason':reason}); out={'state':state}
        elif op=='tasks':
            out=[{**dict(x),'definition':json.loads(x['definition'])} for x in con.execute('SELECT t.* FROM tasks t JOIN issues i ON i.id=t.issue_id AND i.revision=t.revision ORDER BY i.priority,i.created,t.task_id')]
        elif op=='claim-task':
            r=issue(data['id']); tid=ident(data['task_id']); run=ident(data['run_id'])
            if con.execute("SELECT 1 FROM control WHERE key='paused' AND value='true'").fetchone(): raise ValueError('Engine pausado')
            if r['state'] not in ('READY','IN_DEVELOPMENT') or not r['eligible'] or r['revision']!=data['revision']: raise ValueError('Issue não executável')
            require_approval(con, r)
            t=con.execute('SELECT * FROM tasks WHERE issue_id=? AND revision=? AND task_id=?',(r['id'],r['revision'],tid)).fetchone()
            if not t or t['state']!='READY': raise ValueError('Subtarefa não está READY')
            definition=json.loads(t['definition']); role=t['track']
            for dep in definition.get('dependencies',[]):
                d=con.execute('SELECT state FROM tasks WHERE issue_id=? AND revision=? AND task_id=?',(r['id'],r['revision'],dep)).fetchone()
                if not d or d['state']!='DONE': raise ValueError('Dependência não concluída')
            names=data['resources']; active=[x['name'] for x in con.execute('SELECT name FROM resources')]
            for name in names:
                for other in active:
                    if name==other or (name.startswith('path:') and other.startswith('path:') and (name.startswith(other+'/') or other.startswith(name+'/'))): raise ValueError('Recurso em uso')
            con.execute('INSERT INTO jobs(run_id,issue_id,revision,role,stage,state,started) VALUES(?,?,?,?,?,?,?)',(run,r['id'],r['revision'],role,'implement','RUNNING',now()))
            con.execute('INSERT INTO task_runs VALUES(?,?,?,?)',(run,r['id'],r['revision'],tid))
            for name in sorted(set(names)): con.execute('INSERT INTO resources VALUES(?,?)',(name,run))
            con.execute('UPDATE tasks SET state=? WHERE issue_id=? AND revision=? AND task_id=?',('IMPLEMENTING',r['id'],r['revision'],tid))
            con.execute('UPDATE issues SET state=?,reason=? WHERE id=?',('IN_DEVELOPMENT','',r['id'])); event('TASK_CLAIMED',r['id'],{'run_id':run,'task_id':tid,'role':role}); out={'run_id':run}
        elif op=='finish-task':
            run=ident(data['run_id']); j=con.execute('SELECT j.*,t.task_id FROM jobs j JOIN task_runs t USING(run_id) WHERE j.run_id=?',(run,)).fetchone()
            if not j or j['state']!='RUNNING': raise ValueError('Despacho não está ativo')
            r=issue(j['issue_id']); stale=r['revision']!=j['revision'] or not r['eligible']; success=bool(data['success']) and not stale; result=data.get('result',{}); reason=data.get('reason','')
            con.execute('UPDATE jobs SET state=?,finished=?,result=? WHERE run_id=?',('SUCCEEDED' if success else ('SUPERSEDED' if stale else 'FAILED'),now(),enc(result),run)); con.execute('DELETE FROM resources WHERE run_id=?',(run,))
            con.execute('UPDATE tasks SET state=?,commit_sha=? WHERE issue_id=? AND revision=? AND task_id=?',('DONE' if success else 'BLOCKED',result.get('commit_sha'),j['issue_id'],j['revision'],j['task_id']))
            if stale: state='RECONCILE_REQUIRED'
            elif not success: state='BLOCKED'
            elif con.execute("SELECT 1 FROM tasks WHERE issue_id=? AND revision=? AND state='BLOCKED'",(r['id'],r['revision'])).fetchone(): state='BLOCKED'; reason=r['reason'] or 'Outra subtarefa bloqueada'
            elif con.execute("SELECT 1 FROM tasks WHERE issue_id=? AND revision=? AND state!='DONE'",(r['id'],r['revision'])).fetchone(): state='IN_DEVELOPMENT'
            else: state='VALIDATING'
            con.execute('UPDATE issues SET state=?,reason=? WHERE id=?',(state,reason,r['id'])); event('TASK_FINISHED',r['id'],{'run_id':run,'task_id':j['task_id'],'state':state,'reason':reason}); out={'state':state}
        elif op=='verification-claim':
            run=ident(data['run_id']); j=con.execute("SELECT state FROM jobs WHERE run_id=?",(run,)).fetchone()
            if not j or j['state']!='RUNNING': raise ValueError('Run não está ativo')
            key='verify:'+run
            if con.execute('SELECT 1 FROM control WHERE key=?',(key,)).fetchone(): raise ValueError('Verificação em curso ou interrompida: reconciliar manualmente')
            con.execute('INSERT INTO control VALUES(?,?)',(key,now())); out={'claimed':True}
        elif op=='verification-release':
            con.execute('DELETE FROM control WHERE key=?',('verify:'+ident(data['run_id']),)); out={'released':True}
        elif op=='task-run':
            j=con.execute('SELECT j.*,t.task_id FROM jobs j JOIN task_runs t USING(run_id) WHERE j.run_id=?',(ident(data['run_id']),)).fetchone();
            if not j: raise ValueError('Despacho inexistente')
            out=rowdict(j)
        elif op=='block':
            r=issue(data['id']);
            if con.execute("SELECT 1 FROM jobs WHERE issue_id=? AND state='RUNNING'",(r['id'],)).fetchone(): raise ValueError('Execução ainda ativa')
            con.execute('UPDATE issues SET state=?,reason=? WHERE id=?',('BLOCKED',data['reason'],r['id'])); event('BLOCKED',r['id'],{'reason':data['reason']}); out={'state':'BLOCKED'}
        elif op=='retry':
            r=issue(data['id']);
            if r['state'] not in ('BLOCKED','RECONCILE_REQUIRED','PAUSED') or not r['eligible']: raise ValueError('Retry não elegível')
            if con.execute("SELECT 1 FROM task_runs WHERE issue_id=?",(r['id'],)).fetchone(): raise ValueError('Há implementação registrada: reconciliação técnica necessária; não redefinir plano automaticamente')
            if con.execute("SELECT 1 FROM jobs WHERE issue_id=? AND state='RUNNING'",(r['id'],)).fetchone(): raise ValueError('Execução ativa')
            con.execute('DELETE FROM tasks WHERE issue_id=? AND revision=?',(r['id'],r['revision'])); con.execute('UPDATE issues SET state=?,reason=?,plan=NULL WHERE id=?',('IMPORTED','',r['id'])); event('RETRY_REQUESTED',r['id'],{}); out={'state':'IMPORTED'}
        elif op in ('pause','resume'):
            con.execute('INSERT INTO control VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value',('paused','true' if op=='pause' else 'false')); event(op.upper(),None,{}); out={'paused':op=='pause'}
        elif op=='control': out={'paused':bool(con.execute("SELECT 1 FROM control WHERE key='paused' AND value='true'").fetchone())}
        elif op == "review-start":
            row = issue(data["id"])
            require_approval(con, row)
            track = data["track"]
            if track not in ("frontend", "backend") or row["state"] != "VALIDATING" or not row["eligible"] or row["revision"] != data["revision"]:
                raise ValueError("Review fora do estado vigente")
            if con.execute("SELECT 1 FROM control WHERE key='paused' AND value='true'").fetchone():
                raise ValueError("Engine pausado")
            tasks = con.execute("SELECT state,commit_sha FROM tasks WHERE issue_id=? AND revision=? AND repo=? AND track=?", (row["id"], row["revision"], data["repo"], track)).fetchall()
            if not tasks or any(t["state"] != "DONE" for t in tasks) or data["sha"] not in [t["commit_sha"] for t in tasks]:
                raise ValueError("SHA sem implementação aceita")
            run = ident(data["run_id"])
            con.execute("INSERT INTO jobs(run_id,issue_id,revision,role,stage,state,started,result) VALUES(?,?,?,?,?,'RUNNING',?,?)", (run,row["id"],row["revision"],track,"review",now(),enc(data)))
            event("REVIEW_STARTED",row["id"],data)
            out = {"run_id":run}
        elif op == "review-finish":
            job = con.execute("SELECT * FROM jobs WHERE run_id=? AND stage='review' AND state='RUNNING'", (ident(data["run_id"]),)).fetchone()
            if not job:
                raise ValueError("Review inativo")
            binding = json.loads(job["result"])
            row = issue(job["issue_id"])
            current = row["eligible"] and row["revision"] == job["revision"] and row["state"] == "VALIDATING"
            if any(binding[k] != data[k] for k in ("id","revision","repo","track","sha")):
                raise ValueError("Parecer de outra revisão")
            outcome = data["outcome"] if current else "STALE"
            if outcome not in ("PASS","CHANGES_REQUIRED","STALE"):
                raise ValueError("Resultado inválido")
            con.execute("UPDATE jobs SET state=?,finished=?,result=? WHERE run_id=?", (outcome,now(),enc(data),job["run_id"]))
            event("REVIEW_"+outcome,row["id"],data)
            out = {"outcome":outcome}
        elif op == "request-correction":
            row = issue(data["id"])
            require_approval(con, row)
            if row["state"] != "VALIDATING" or not row["eligible"]:
                raise ValueError("Issue não disponível para correção")
            if con.execute("SELECT 1 FROM jobs WHERE issue_id=? AND state='RUNNING'", (row['id'],)).fetchone():
                raise ValueError("Execução ainda ativa")
            task = con.execute("SELECT * FROM tasks WHERE issue_id=? AND revision=? AND task_id=?", (row['id'],row['revision'],ident(data['task_id']))).fetchone()
            if not task or task['state'] != 'DONE':
                raise ValueError("Subtarefa não concluída")
            review = con.execute("SELECT result,state FROM jobs WHERE issue_id=? AND revision=? AND role=? AND stage='review' ORDER BY started DESC", (row['id'],row['revision'],task['track'])).fetchall()
            matching = [r for r in review if json.loads(r['result'])['repo'] == task['repo'] and json.loads(r['result'])['sha'] == task['commit_sha']]
            if not matching or matching[0]['state'] != 'CHANGES_REQUIRED':
                raise ValueError("Parecer de correção vigente ausente")
            count = con.execute("SELECT COUNT(*) FROM events WHERE issue_id=? AND kind='CORRECTION_REQUESTED'", (row['id'],)).fetchone()[0]
            if count >= 3:
                raise ValueError("Limite de correções atingido; intervenção do Maestro necessária")
            con.execute("UPDATE tasks SET state='READY' WHERE issue_id=? AND revision=? AND task_id=?", (row['id'],row['revision'],task['task_id']))
            con.execute("UPDATE issues SET state='IN_DEVELOPMENT',reason=? WHERE id=?", ('Correção solicitada pelo operador',row['id']))
            event('CORRECTION_REQUESTED',row['id'],{'task_id':task['task_id'],'review':json.loads(matching[0]['result']),'revision':row['revision']})
            out = {'state':'IN_DEVELOPMENT','task_id':task['task_id']}
        elif op == "review-status":
            records = con.execute("SELECT state,result FROM jobs WHERE issue_id=? AND revision=? AND role=? AND stage='review' ORDER BY started DESC", (data["id"],data["revision"],data["track"])).fetchall()
            out = {"status":"PENDING_INDEPENDENT_REVIEW"}
            for record in records:
                result = json.loads(record["result"])
                if result["repo"] == data["repo"] and result["sha"] == data["sha"]:
                    out = {"status":record["state"]}
                    break
        elif op=='jobs': out=[rowdict(r) for r in con.execute('SELECT * FROM jobs ORDER BY started')]
        elif op=='events': out=[rowdict(r) for r in con.execute('SELECT * FROM events ORDER BY seq')]
        elif op=='backup':
            raise ValueError('Use backup.py para cópia consistente')
        else: raise ValueError('Operação desconhecida')
    con.close(); print(enc(out))
if __name__=='__main__':
    try: main()
    except (ValueError,KeyError,TypeError,sqlite3.Error, OSError) as e:
        print(f'Falha de persistência: {type(e).__name__}: {e}',file=sys.stderr); sys.exit(1)

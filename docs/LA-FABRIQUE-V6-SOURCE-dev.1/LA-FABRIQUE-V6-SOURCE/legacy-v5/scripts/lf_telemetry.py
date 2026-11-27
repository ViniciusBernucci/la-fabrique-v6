#!/usr/bin/env python3
"""Le Fabrique observability: append-only JSONL events, derived Markdown and CSV.

Python 3.10+. No external packages. Never assumes agent token/cost numbers.
"""
from __future__ import annotations
import argparse, csv, datetime as dt, json, os, re, secrets, sys
from pathlib import Path
from contextlib import contextmanager

ROOT=Path('.lefabrique/observabilidade')
COLUMNS=['run_id','task_id','agent','stage','provider','model','skill','started_at','ended_at','duration_seconds','outcome','input_tokens','output_tokens','cached_tokens','api_billed_usd','api_estimated_usd','subscription_allocated_usd','effective_cost_usd','cost_basis']

def now(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')
def clean(value):
    s=str(value or '')[:6000]
    s=re.sub(r'(?i)(authorization\s*[:=]\s*(?:bearer\s+)?|(?:api[_-]?key|token|password|secret)\s*[:=]\s*)[^\s,;]+', r'\1[REDACTED]',s)
    s=re.sub(r'(?i)\b(?:sk|pk|ghp|gho|github_pat)_[A-Za-z0-9_\-]{10,}', '[REDACTED_KEY]', s)
    return s

@contextmanager
def lock(path):
    path.parent.mkdir(parents=True,exist_ok=True)
    f=open(path,'a+b')
    try:
        if os.name == 'nt':
            import msvcrt
            f.seek(0)
            f.write(b'0'); f.flush(); f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        yield
    finally:
        if os.name == 'nt':
            f.seek(0); msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_UN)
        f.close()

def append(path,obj):
    with lock(path.parent/'.telemetry.lock'):
        with path.open('a',encoding='utf-8',newline='\n') as f:
            f.write(json.dumps(obj,ensure_ascii=False,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())

def records(path):
    if not path.exists():return []
    res=[]
    for line in path.read_text(encoding='utf-8').splitlines():
        try:res.append(json.loads(line))
        except json.JSONDecodeError:pass
    return res

def run_id():return dt.datetime.now(dt.timezone.utc).strftime('LF-%Y%m%dT%H%M%S-')+secrets.token_hex(4)
def event(name,level,agent,stage,task_id='',rid='',msg='',**kw):
    entry={'event_id':run_id(),'timestamp_utc':now(),'event':name,'level':level,'run_id':rid,'task_id':task_id,'agent':agent,'stage':stage,'message':clean(msg)}
    for k,v in kw.items():
        if v not in (None,''):entry[k]=clean(v) if k in ('command','stderr','stdout','confirmed_cause','hypothesis','evidence','effect','resolution') else v
    append(ROOT/'execucoes.jsonl',entry)
    if level in ('ERROR','CRITICAL'):append(ROOT/'erros.jsonl',entry)
    return entry

def get_runs():
    runs={}
    for e in records(ROOT/'execucoes.jsonl'):
        rid=e.get('run_id')
        if not rid:continue
        row=runs.setdefault(rid,{'run_id':rid})
        typ=e.get('event')
        if typ=='START':
            for key in ['task_id','agent','stage','provider','model','skill']:
                row[key]=e.get(key,'')
            row['started_at']=e.get('timestamp_utc')
        if typ in ('FINISH','FAIL'):
            row['ended_at']=e.get('timestamp_utc')
            row['outcome']=e.get('outcome') or ('FAILED' if typ=='FAIL' else 'UNKNOWN')
            for key in ['input_tokens','output_tokens','cached_tokens','api_billed_usd','api_estimated_usd','subscription_allocated_usd','effective_cost_usd','cost_basis']:
                if key in e:row[key]=e[key]
    for r in runs.values():
        try:
            a=dt.datetime.fromisoformat(r['started_at']);b=dt.datetime.fromisoformat(r['ended_at']);r['duration_seconds']=round((b-a).total_seconds(),3)
        except (KeyError,ValueError,TypeError):r['duration_seconds']=None
        for key in ('input_tokens','output_tokens','cached_tokens','api_billed_usd','api_estimated_usd','subscription_allocated_usd','effective_cost_usd'):
            r.setdefault(key,None)
    return list(runs.values())

def report():
    ROOT.mkdir(parents=True,exist_ok=True)
    runs=get_runs();err=records(ROOT/'erros.jsonl')
    out=ROOT/'custos-agentes.csv'
    with out.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=COLUMNS,extrasaction='ignore');writer.writeheader();writer.writerows(runs)
    metrics=ROOT/'metricas-execucoes.jsonl'
    metrics.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in runs),encoding='utf-8')
    measured=sum(1 for r in runs if r.get('api_billed_usd') is not None)
    billed=sum(float(r['api_billed_usd']) for r in runs if r.get('api_billed_usd') is not None)
    failed=sum(1 for r in runs if r.get('outcome')=='FAILED')
    finished=sum(1 for r in runs if r.get('ended_at'))
    lines=['# Benchmark da Le Fabrique','',f'**Gerado em UTC:** {now()}  ',f'**Execuções iniciadas:** {len(runs)}  ',f'**Finalizadas:** {finished}  ',f'**Com falha:** {failed}  ',f'**Com cobrança API efetivamente informada:** {measured}  ',f'**Total cobrado por API informado (USD):** {billed:.6f}  ','',
        '> Atenção: valores sem medição são N/D; a soma acima cobre somente custos informados e NÃO é o custo total da fábrica. Custos de assinaturas CLI não são custos unitários por tarefa.','',
        '| Run | Issue | Agente | Etapa | Duração (s) | Resultado | API faturada (USD) | Tokens entrada/saída |','|---|---|---|---|---:|---|---:|---|']
    for r in runs[-200:]:
        tokens='N/D' if r.get('input_tokens') is None and r.get('output_tokens') is None else f'{r.get("input_tokens") or 0}/{r.get("output_tokens") or 0}'
        lines.append('| '+ ' | '.join([str(r.get('run_id',''))[:28],str(r.get('task_id',''))[:30],str(r.get('agent',''))[:24],str(r.get('stage',''))[:22],str(r.get('duration_seconds') if r.get('duration_seconds') is not None else 'N/D'),str(r.get('outcome','EM ANDAMENTO')),str(r.get('api_billed_usd') if r.get('api_billed_usd') is not None else 'N/D'),tokens])+' |')
    # Comparisons per agent/provider; unknown costs are never treated as zero.
    by_agent={}
    for r in runs:
        key=(r.get('agent') or 'N/D', r.get('provider') or 'N/D', r.get('model') or 'N/D')
        g=by_agent.setdefault(key,{'runs':0,'failed':0,'durations':[],'billed':0.,'cost_samples':0,'token_samples':0,'inputs':0,'outputs':0})
        g['runs']+=1;g['failed']+=(r.get('outcome')=='FAILED')
        if r.get('duration_seconds') is not None:g['durations'].append(r['duration_seconds'])
        if r.get('api_billed_usd') is not None:g['billed']+=float(r['api_billed_usd']);g['cost_samples']+=1
        if r.get('input_tokens') is not None or r.get('output_tokens') is not None:
            g['token_samples']+=1;g['inputs']+=int(r.get('input_tokens') or 0);g['outputs']+=int(r.get('output_tokens') or 0)
    lines+=['','## Comparação por agente, provedor e modelo','',
            '| Agente | Provedor | Modelo | Runs | Falhas | Tempo médio (s) | Cobrança API informada (USD) | Amostras com custo | Tokens entrada/saída medidos |',
            '|---|---|---|---:|---:|---:|---:|---:|---|']
    for (agent,prov,model),g in sorted(by_agent.items()):
        avg=f'{sum(g["durations"])/len(g["durations"]):.1f}' if g['durations'] else 'N/D'
        tokens=f'{g["inputs"]}/{g["outputs"]}' if g['token_samples'] else 'N/D'
        lines.append(f'| {agent} | {prov} | {model} | {g["runs"]} | {g["failed"]} | {avg} | {g["billed"]:.6f} | {g["cost_samples"]}/{g["runs"]} | {tokens} |')
    lines+=['','### Como interpretar',
            '- **N/D significa ausência de medição**, não custo zero.',
            '- Compare tarefas equivalentes; risco, escopo e retrabalho afetam a média.',
            '- Custo estimado e rateio de assinatura ficam no CSV por execução, separados da cobrança API real.',
            '- Não inferir custo por tarefa a partir dos anéis de uso do Maestri.', '']
    (ROOT/'BENCHMARK-DA-FABRICA.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    lines=['# Erros de execução da Le Fabrique','',f'**Gerado em UTC:** {now()}  ',f'**Eventos de erro registrados:** {len(err)}','',
           '| Evento | Quando (UTC) | Issue | Agente | Etapa | Código | Descrição | Causa confirmada | Hipótese | Evidência |','|---|---|---|---|---|---|---|---|---|---|']
    def cell(s):return clean(s).replace('|','\\|').replace('\n',' ')[:160]
    for e in err[-200:]:
        lines.append('| '+' | '.join(cell(e.get(k,'')) for k in ('event_id','timestamp_utc','task_id','agent','stage','exit_code','message','confirmed_cause','hypothesis','evidence'))+' |')
    (ROOT/'ERROS-DA-FABRICA.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    improvements=ROOT/'melhorias'/'MELHORIAS-PENDENTES.md';improvements.parent.mkdir(parents=True,exist_ok=True)
    if not improvements.exists():improvements.write_text('# Melhorias pendentes\n\n> Propostas revisadas pelo LF Maestro; não aplicar automaticamente.\n',encoding='utf-8')
    return {'runs':len(runs),'errors':len(err),'actual_api_cost_reported_usd':billed,'report':str(ROOT/'BENCHMARK-DA-FABRICA.md')}

def main():
    global ROOT
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',default=str(ROOT));sub=p.add_subparsers(dest='action',required=True)
    st=sub.add_parser('start');st.add_argument('--agent',required=True);st.add_argument('--stage',required=True);st.add_argument('--task-id',default='');st.add_argument('--provider',default='');st.add_argument('--model',default='');st.add_argument('--skill',default='')
    ev=sub.add_parser('event');ev.add_argument('--agent',required=True);ev.add_argument('--stage',required=True);ev.add_argument('--task-id',default='');ev.add_argument('--run-id',default='');ev.add_argument('--level',choices=['INFO','WARN','ERROR','CRITICAL'],default='INFO');ev.add_argument('--message',required=True);ev.add_argument('--exit-code',type=int);ev.add_argument('--command',default='');ev.add_argument('--confirmed-cause',default='');ev.add_argument('--hypothesis',default='');ev.add_argument('--evidence',default='');ev.add_argument('--effect',default='');ev.add_argument('--resolution',default='')
    fin=sub.add_parser('finish');fin.add_argument('--run-id',required=True);fin.add_argument('--outcome',required=True,choices=['SUCCESS','FAILED','BLOCKED','CANCELLED']);
    for key in ('input-tokens','output-tokens','cached-tokens'):fin.add_argument('--'+key,type=int)
    for key in ('api-billed-usd','api-estimated-usd','subscription-allocated-usd','effective-cost-usd'):fin.add_argument('--'+key,type=float)
    fin.add_argument('--cost-basis',default='')
    sub.add_parser('report')
    a=p.parse_args();ROOT=Path(a.out)
    if a.action=='finish' and any(getattr(a,k) is not None for k in ('api_billed_usd','api_estimated_usd','subscription_allocated_usd','effective_cost_usd')) and not a.cost_basis:
        p.error('--cost-basis é obrigatório quando você registra qualquer valor de custo')
    if a.action=='start':
        rid=run_id();event('START','INFO',a.agent,a.stage,a.task_id,rid,provider=a.provider,model=a.model,skill=a.skill);print(rid)
    elif a.action=='event':
        d={key:getattr(a,key) for key in ['exit_code','command','confirmed_cause','hypothesis','evidence','effect','resolution']}
        e=event('EVENT',a.level,a.agent,a.stage,a.task_id,a.run_id,a.message,**d);print(e['event_id'])
    elif a.action=='finish':
        e=event('FAIL' if a.outcome=='FAILED' else 'FINISH','ERROR' if a.outcome=='FAILED' else 'INFO','','','',a.run_id,a.outcome,outcome=a.outcome,**{k:getattr(a,k) for k in ['input_tokens','output_tokens','cached_tokens','api_billed_usd','api_estimated_usd','subscription_allocated_usd','effective_cost_usd','cost_basis'] if getattr(a,k) is not None})
        print(e['event_id'])
    else:print(json.dumps(report(),ensure_ascii=False))

if __name__=='__main__':
    try:main()
    except Exception as e:
        print('Telemetry error:',clean(str(e)),file=sys.stderr);sys.exit(1)

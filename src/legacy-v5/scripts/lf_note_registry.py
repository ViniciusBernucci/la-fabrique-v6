#!/usr/bin/env python3
"""Conservative crosswalk for ClickUp task IDs to Maestri linked Note IDs.
Never creates canvas nodes. Creation/file-in-fichario is done by Maestri CLI in the installed version.
"""
from __future__ import annotations
import argparse, json, re, sys, tempfile, os
from pathlib import Path

def load(path):
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
def save(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.note-map-')
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False,indent=2,sort_keys=True);f.write('\n')
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--intake',default='.lefabrique/intake')
    a.add_argument('--registry',default='.lefabrique/maestri-note-registry.json')
    sub=a.add_subparsers(dest='cmd',required=True)
    sub.add_parser('pending')
    p=sub.add_parser('register');p.add_argument('--task-id',required=True);p.add_argument('--note-id',required=True);p.add_argument('--fichario',default='LF — Issues em progresso')
    p=sub.add_parser('forget');p.add_argument('--task-id',required=True);p.add_argument('--confirm',action='store_true')
    x=a.parse_args();regp=Path(x.registry);reg=load(regp);man=load(Path(x.intake)/'manifest.json');tasks=man.get('tasks',{})
    if x.cmd=='pending':
        out=[]
        for task_id,task in sorted(tasks.items()):
            if task_id not in reg:
                out.append({'task_id':task_id,'note_file':str(Path(x.intake)/task.get('note_file',f'issues/{task_id}/MAESTRI-NOTA.md')),'action':'RECONCILE_OR_IMPORT'})
        for task_id in sorted(set(reg)-set(tasks)):
            out.append({'task_id':task_id,'note_id':reg[task_id].get('note_id'),'action':'MOVE_TO_HISTORY_AFTER_CONFIRMATION'})
        print(json.dumps({'pending':out,'count':len(out)},ensure_ascii=False,indent=2));return
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,100}',x.task_id):raise SystemExit('ID da tarefa inválido')
    if x.cmd=='register':
        if x.task_id not in tasks:raise SystemExit('Tarefa não está ativa no manifesto; não registrar')
        if not x.note_id.strip():raise SystemExit('É necessário ID verdadeiro da nota retornado pela CLI Maestri')
        if x.task_id in reg and reg[x.task_id].get('note_id')!=x.note_id:raise SystemExit('Conflito: nota já mapeada a outro ID; reconciliar primeiro')
        reg[x.task_id]={'note_id':x.note_id,'fichario':x.fichario,'file':tasks[x.task_id].get('note_file'),'status':'IMPORTED_CONFIRMED'}
    else:
        if not x.confirm:raise SystemExit('forget exige --confirm e não remove o nó do canvas')
        reg.pop(x.task_id,None)
    save(regp,reg);print('OK',x.task_id)
if __name__=='__main__':main()

"""Read-only ClickUp and Jira Cloud adapters. No network calls from issue-provided URLs."""
import json,sys,os,re,base64,urllib.parse,urllib.request,urllib.error
from pathlib import Path
import clickup_v5 as cu
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None
opener=urllib.request.build_opener(NoRedirect)
def get(url,auth):
    with opener.open(urllib.request.Request(url,headers={'Authorization':auth,'Accept':'application/json'}),timeout=45) as r:
        return json.loads(r.read(20*1024*1024))
def inline(text):
    return text if re.search(r'^#{1,6}\s+.*\b(?:PRD|especificação|requisitos)\b|\bCA-\d+\b|critérios? de aceite',text,re.I|re.M) else ''
def normalize_clickup(item,cfg,token=None):
    s=cu.record_for(item,cfg['workspace_id'],token,fetch_doc=bool(token)); text=s['description']; status=s['status']; eligible=(status==cfg['status'] and cfg['assignee_id'] in s['assignees']); pri=(item.get('priority') or {}).get('id'); title=next((m.group(1) for m in re.finditer(r'^#\s+(.+)$',text,re.M)),s['name'])
    return {'id':s['id'],'title':title,'external_title':s['name'],'description':text,'prd':s['prd'] or inline(text),'raw_document':None,'status':status,'assignee':s['assignees'],'due':s['due_date_ms'],'created':str(item.get('date_created') or ''),'priority':int(pri) if str(pri) in ('1','2','3','4') else 5,'eligible':eligible,'warnings':s['warnings'],'document_access_incomplete':bool(token and any('NÃO recuperado' in w for w in s['warnings'])),'provider':'clickup','url':s['url']}
def adf(x):
    if isinstance(x,str): return x
    if not isinstance(x,dict): return ''
    if x.get('type')=='text': return x.get('text','')
    if x.get('type')=='hardBreak': return '\n'
    t=''.join(adf(y) for y in x.get('content',[])); return t+'\n' if x.get('type') in ('paragraph','heading','listItem','tableRow','codeBlock') else t

def jira_normalize(item):
    f=item['fields']; raw=f.get('description'); desc=adf(raw); pri=(f.get('priority') or {}).get('name','').lower()
    return {'id':str(item['id']),'external_title':f['summary'],'title':f['summary'],'description':desc,'prd':inline(desc),'raw_document':raw,'status':(f.get('status') or {}).get('name'),'assignee':(f.get('assignee') or {}).get('accountId'),'created':f.get('created'),'due':f.get('duedate'),'priority':{'highest':1,'high':2,'medium':3,'low':4,'lowest':5}.get(pri,5),'eligible':True,'provider':'jira','external_key':item.get('key')}
def main():
    cfg=json.load(sys.stdin); provider=cfg['provider']; fixture=cfg.get('fixture'); rows=[]
    if provider=='clickup':
        if not re.fullmatch(r'\d+',cfg['workspace_id']) or not re.fullmatch(r'\d+',cfg['assignee_id']): raise ValueError('Workspace e responsável precisam de IDs numéricos')
        if fixture:
            items=json.loads(Path(fixture).read_text(encoding='utf-8'))['tasks']; rows=[normalize_clickup(i,cfg) for i in items]
        else:
            token=os.environ.get('CLICKUP_API_TOKEN') or os.environ.get('CLICKUP_TOKEN');
            if not token: raise ValueError('Token ClickUp ausente')
            tasks,_=cu.fetch_tasks(token,cfg['workspace_id'],cfg['assignee_id'],cfg['status']); rows=[normalize_clickup(i,cfg,token) for i in tasks.values()]
            for old in cfg.get('known_ids',[]):
                if old in tasks or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,100}',old): continue
                try:
                    item=cu.api_get(token,'/v2/task/'+urllib.parse.quote(old,safe=''),{'include_markdown_description':'true'}); row=normalize_clickup(item,cfg,token)
                    # Direct GET must confirm workspace before admission; if response lacks workspace, preserve as unconfirmed.
                    if str(item.get('team_id') or item.get('workspace_id') or '')!=cfg['workspace_id']: continue
                    if row['id']==old: rows.append(row)
                except (RuntimeError,ValueError,KeyError): pass
    elif provider=='jira':
        if fixture: rows=[jira_normalize(i) for i in json.loads(Path(fixture).read_text(encoding='utf-8'))['issues']]
        else:
            site=cfg['site'].rstrip('/'); u=urllib.parse.urlsplit(site)
            if u.scheme!='https' or not re.fullmatch(r'[a-zA-Z0-9-]+\.atlassian\.net',u.netloc) or u.path or u.query or u.fragment: raise ValueError('Site Jira Cloud inválido')
            email=os.environ.get('JIRA_EMAIL'); token=os.environ.get('JIRA_API_TOKEN'); jql=cfg.get('jql','').strip()
            if not email or not token or not jql: raise ValueError('Jira: autenticação e JQL obrigatórios')
            auth='Basic '+base64.b64encode((email+':'+token).encode()).decode(); page=None; seen=set()
            for _ in range(100):
                params={'jql':jql,'fields':'summary,description,status,assignee,priority,created,duedate','maxResults':100}
                if page: params['nextPageToken']=page
                obj=get(site+'/rest/api/3/search/jql?'+urllib.parse.urlencode(params),auth); rows.extend(jira_normalize(i) for i in obj['issues']); page=obj.get('nextPageToken')
                if obj.get('isLast') is True: break
                if not page or page in seen: raise ValueError('Paginação Jira inconclusiva')
                seen.add(page)
            else: raise ValueError('Limite de paginação Jira atingido')
    else: raise ValueError('Provedor inválido')
    # Source identity lives in one configured project/provider; never silently switch provider.
    identity={'provider':provider,'fixture':bool(fixture),'origin':cfg.get('workspace_id') if provider=='clickup' else cfg.get('site')}
    print(json.dumps({'issues':rows,'complete':True,'identity':identity},ensure_ascii=False))
if __name__=='__main__':
    try: main()
    except Exception as e: print('Intake falhou: '+type(e).__name__,file=sys.stderr); sys.exit(1)

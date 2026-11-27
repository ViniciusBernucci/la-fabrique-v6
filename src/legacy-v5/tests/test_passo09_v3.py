import importlib.util
from pathlib import Path
import tempfile, json, unittest
BASE=Path(__file__).parents[1]/'scripts'/'clickup_maestri_intake.py'
spec=importlib.util.spec_from_file_location('lf',BASE)
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
class TestV2(unittest.TestCase):
 def item(self, id='one', name='Primeiro', due='100'):
  return {'id':id,'name':name,'status':{'status':'EM PROGRESSO'},'due_date':due,
          'assignees':[{'id':'123'}],'markdown_description':'## PRD\nA\n## Critérios de aceite\nB'}
 def test_metadata_update_and_no_duplicates(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)
   r,m,i=mod.build_payload({'one':self.item()},'90132843215','123','',fetch_doc=False)
   s=mod.publish(out,r,m,i)
   self.assertEqual(s['new_ids'],['one']);self.assertEqual(s['updated'],0)
   self.assertTrue((out/'issues/one/MAESTRO-BRIEF.md').exists())
   r,m,i=mod.build_payload({'one':self.item(due='200')},'90132843215','123','',fetch_doc=False)
   s=mod.publish(out,r,m,i)
   self.assertEqual(s['updated_ids'],['one'])
   self.assertEqual((out/'ISSUES-ATIVAS.md').read_text().count('(`one`)'),1)
 def test_durable_pending_until_ack(self):
  with tempfile.TemporaryDirectory() as d:
   out=Path(d)
   r,m,i=mod.build_payload({'one':self.item()},'90132843215','123','',fetch_doc=False)
   mod.publish(out,r,m,i)
   self.assertEqual(json.loads((out/'maestro-pending.json').read_text())['pending_count'],1)
   mod.publish(out,r,m,i) # unchanged run must retain handoff
   self.assertEqual(json.loads((out/'maestro-pending.json').read_text())['pending_count'],1)
   ack={'schema_version':1,'acknowledged':{'one':{'content_sha256':r['one']['content_sha256'],'disposition':'BLOCKED'}}}
   mod.atomic_write(out/'maestro-ack.json',mod.render_json(ack))
   mod.publish(out,r,m,i)
   self.assertEqual(json.loads((out/'maestro-pending.json').read_text())['pending_count'],0)
   r2,m2,i2=mod.build_payload({'one':self.item(name='Nova descricao')},'90132843215','123','',fetch_doc=False)
   mod.publish(out,r2,m2,i2)
   self.assertEqual(json.loads((out/'maestro-pending.json').read_text())['pending_count'],1)
 def test_missing_prd_blocks(self):
  r,m,i=mod.build_payload({'one':{'id':'one','name':'Sem PRD','assignees':[{'id':'123'}],'status':{'status':'EM PROGRESSO'},'description':'Olhe esse arquivo'}},'90132843215','123','',fetch_doc=False)
  self.assertEqual(r['one']['intake_status'],'PENDENTE_REVISAO')
if __name__=='__main__':unittest.main()

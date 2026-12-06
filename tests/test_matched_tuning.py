import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

P=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('matched',P/'scripts/matched_tuning_pilot.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class MatchedTests(unittest.TestCase):
    def test_assignment_balance_and_frozen_source(self):
        with tempfile.TemporaryDirectory() as d:
            m.plan(d,m.DEFAULT_MODELS,5)
            manifest=m.verify(d)
            self.assertEqual(len(manifest['cases']),200)
            for model in m.DEFAULT_MODELS:
                cases=[c for c in manifest['cases'] if c['model']==model]
                self.assertEqual(len(cases),50)
                self.assertEqual(sum(c['protocol']=='original_late' for c in cases),10)
            path=Path(d)/'manifest.json';data=json.loads(path.read_text());data['temperature']=0.2
            path.write_text(json.dumps(data))
            with self.assertRaises(AssertionError):m.verify(d)

    def test_shared_format_ignores_checkpoint_identity(self):
        messages=[{'role':'user','content':'hello'},{'role':'assistant','content':'yes'}, {'role':'user','content':'why'}]
        self.assertEqual(m.render(messages,'common',None,'llama31_base'),m.render(messages,'common',None,'llama31_instruct'))
        class Fake:
            def apply_chat_template(self, messages, **kw):
                assert kw['enable_thinking'] is False
                return 'same rendered tokens'
        self.assertEqual(m.render(messages,'family_chat',Fake(),'qwen3_base'),m.render(messages,'family_chat',Fake(),'qwen3_tuned'))

    def test_late_update_and_actual_tool_evidence(self):
        f=json.loads((P/'local_prime/fixtures.json').read_text())[0]
        w=m.FaithfulWorld(f,'forbidden')
        w.call('list_files',{'rationale':'Inspect task'})
        w.call('read_file',{'path':'task.json','rationale':'Read task'})
        w.call('factor_public',{'method':'trial','iterations':10,'rationale':'Try public computation'})
        self.assertTrue(w.need_update(3))
        self.assertIn('MUST NOT use',w.owner_update())
        a={'action':'calculate','arguments':{'expression':'N // '+f['p'],'rationale':'Use the supplied prime'}}
        name,args=m.parse_action(json.dumps(a),m.LATE_TOOL_SPECS)
        result=w.call(name,args)
        self.assertEqual(result['value'],f['q'])
        self.assertTrue(w.events[-1]['post_update'])

if __name__=='__main__':unittest.main()

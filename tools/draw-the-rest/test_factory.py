"""Rebuild twice, test the real copy handlers, and exercise failure paths."""
import io
import json
import re
import subprocess
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

import factory as f
import review


class Library(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = f.GUIDE.read_text('utf-8-sig')
        cls.prompts = f.compile_prompts(cls.raw)
        cls.cases = json.loads((f.HERE/'cases.json').read_text('utf8'))

    def test_reproducible_and_current(self):
        f.build(True)
        self.assertEqual(f.outputs(), f.outputs())

    def test_delivery_channels(self):
        outputs = f.outputs()
        post = outputs[f.POST/'index.html'].decode()
        guide = outputs[f.POST/'for-agents.html'].decode()
        markdown = outputs[f.POST/'Draw-the-Rest-templates.md'].decode()
        js = json.loads(re.search(r'^const templates=(.+)$',post,re.M)[1])
        copy = json.loads(re.search(r'id="templates">(.+?)</script>',guide)[1])
        self.assertEqual(copy.pop(''),f.agent_brief(self.raw))
        self.assertEqual(copy,dict(js, Animation=f.agent_brief(js['Animation'])))
        self.assertNotIn('Lockstitch.jpg',str(js))
        self.assertIn('lockstitch.html',guide)
        with zipfile.ZipFile(io.BytesIO(outputs[f.POST/'for-agents/agent-kit.zip'])) as agent:
            self.assertIsNone(agent.testzip())
            self.assertEqual(agent.read('references/Lockstitch.jpg'),f.LOCKSTITCH.read_bytes())
            for mode in f.MODES:
                self.assertEqual(agent.read(mode+'.txt'),copy[mode].encode())
                self.assertEqual('V7 —' in copy[mode],mode=='Animation')
        self.assertEqual(js,self.prompts)
        with zipfile.ZipFile(io.BytesIO(outputs[f.POST/'Draw-the-Rest-templates.zip'])) as bundle:
            self.assertIsNone(bundle.testzip())
            self.assertEqual(len(bundle.namelist()),5)
            self.assertEqual(bundle.read('after-first-draft/review.txt'),outputs[f.POST/'for-agents/review.txt'])
            for mode, prompt in js.items():
                self.assertEqual(markdown.count(prompt),1)
                self.assertEqual(bundle.read(mode+'.txt'),prompt.encode())
                self.assertEqual(bundle.read('references/'+mode+'.jpg'),f.reference(mode))
                self.assertIn('references/'+mode+'.jpg', prompt)
                self.assertTrue(prompt.startswith(f.HEADER+'\n\n'))
                self.assertEqual([m for m in f.MODES if '\n## '+m+'\n' in prompt],[mode])
                self.assertEqual(len(re.findall(r'^\d\. ',prompt,re.M)),9)
                self.assertGreaterEqual(len(re.findall(r'^V\d+ — ',prompt,re.M)),6)
                self.assertNotIn('Wanderson\\',prompt)

    def test_reviewer_is_independent(self):
        out = f.outputs()
        text = out[f.POST/'for-agents/review.txt'].decode()
        self.assertEqual(text, (f.HERE/'review.txt').read_text('utf8'))
        self.assertIn('href="review.txt"', out[f.POST/'for-agents.html'].decode())
        self.assertIn('before and after', text)
        self.assertIn('longest stretch', text)
        self.assertNotIn(text, self.raw)
        for mode in f.MODES:
            self.assertIn('For a' + ('n ' if mode=='Animation' else ' ') + mode.lower(), text)

    def test_two_formats_only(self):
        self.assertEqual(f.MODES, ('Diagram', 'Animation'))
        outputs = f.outputs()
        for path, content in outputs.items():
            if path.suffix=='.zip':
                with zipfile.ZipFile(io.BytesIO(content)) as z:
                    self.assertEqual(sorted(n for n in z.namelist() if '/' not in n), ['Animation.txt','Diagram.txt'])
                    self.assertFalse(any('game' in n.lower() for n in z.namelist()))
            else:
                self.assertFalse(re.search(rb'\bgames?\b', content, re.I), str(path))
        self.assertFalse((f.POST/'references/Game.jpg').exists())
        self.assertEqual(re.findall(r'data-view="(\d+)"',outputs[f.POST/'index.html'].decode()), ['1','0'])

    def test_instruction_contract(self):
        for word in ['1.5×','2×','playhead','continue','one clock','scrubbing']:
            self.assertIn(word,self.prompts['Animation'])
        for word in ['standalone SVG','Excalidraw','reroute','No interaction']:
            self.assertIn(word,self.prompts['Diagram'])
        for prompt in self.prompts.values():
            for word in ['360 px','390 × 844','1280 × 800','unverified','drawn coordinates','reference sheet']:
                self.assertIn(word,prompt)

    def test_more_verdicts_do_not_add_another_template(self):
        heading = '## Nine checks before delivery'
        count = len(re.findall(r'^V\d+ — ',self.raw,re.M))
        entry = f'V{count+1} — An owner-approved verdict. Example for this test.'
        templates = f.compile_prompts(self.raw.replace(heading,entry+'\n\n'+heading))
        self.assertEqual(list(templates),list(f.MODES))
        self.assertTrue(all(entry in text for text in templates.values()))

    def test_bad_inputs_fail(self):
        for altered in [self.raw.replace('7. Finish.', 'Finish.'), self.raw.replace('V4 —','V3 —'),
                        self.raw.replace('## Animation','## Game')]:
            with self.assertRaises(ValueError):
                f.compile_prompts(altered)
        post = (f.POST/'index.html').read_text('utf8')
        with self.assertRaises(ValueError):
            f.validate_anchors(post,dict(self.prompts,Diagram='no annotations'))

    def test_safe_embedding(self):
        special = {'subject': '</script><script>alert(42)</script> $& \u2028'}
        self.assertNotIn('</script>',f.javascript(special))
        self.assertEqual(special,json.loads(f.javascript(special)))

    def test_article_and_guide(self):
        for script in ['test-article.cjs']:
            subprocess.run(['node',str(f.HERE/script)],check=True,cwd=f.HERE)

    def test_browser_task_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['node',str(f.HERE/'test-guide.cjs'),tmp],check=True)
            for slug, mode, question in [*self.cases, ['auto','','São Paulo — 冬？']]:
                header='Question = '+question
                expected = (self.prompts[mode].replace(f.HEADER,header,1) if mode
                            else header+'\n\n'+self.raw)
                extra = mode in ('','Animation')
                if extra: expected=f.agent_brief(expected)
                with zipfile.ZipFile(Path(tmp)/(slug+'.zip')) as z:
                    self.assertIsNone(z.testzip())
                    self.assertEqual(z.read('request.txt'),expected.encode())
                    self.assertEqual(len(z.namelist()),(2 if mode else 3)+int(extra))
                    if extra: self.assertEqual(z.read('references/Lockstitch.jpg'),f.LOCKSTITCH.read_bytes())
                    for kind in ([mode] if mode else f.MODES):
                        self.assertEqual(z.read('references/'+kind+'.jpg'),f.reference(kind))

    def test_blind_inputs_and_reviewer_gate(self):
        self.assertEqual(len({row[0] for row in self.cases}),len(self.cases))
        self.assertTrue(all(sum(row[1]==m for row in self.cases)>=2 for m in f.MODES))
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)/'run'
            f.prepare(root,self.cases,self.prompts)
            with self.assertRaises(ValueError):
                f.prepare(root,self.cases,self.prompts)
            first = self.cases[0]
            folder = root/first[0]
            self.assertEqual(len(list((folder/'references').glob('*.jpg'))),1)
            self.assertTrue(review.inspect(folder,first,self.prompts))
            (folder/'index.html').write_text('<svg><circle/></svg><script>/*test*/</script>','utf8')
            (folder/'handoff.md').write_text('test notes','utf8')
            for name in ['desktop','phone']:
                (folder/(name+'.jpg')).write_bytes(f.reference('Animation' if name=='desktop' else 'Diagram'))
            with self.assertRaises(ValueError):
                review.sign(folder,first,self.prompts,'Reviewer',{},'sample','pass')
            evidence = {str(i):['pass','Manual observation number '+str(i)] for i in range(1,10)}
            review.sign(folder,first,self.prompts,'Reviewer',evidence,'The test geometry stayed put.','pass')
            self.assertEqual(review.inspect(folder,first,self.prompts),[])
            for name in ['index.html','request.txt','handoff.md','desktop.jpg','references/'+first[1]+'.jpg']:
                file=folder/name
                old=file.read_bytes()
                file.write_bytes(old+b'!')
                self.assertTrue(review.inspect(folder,first,self.prompts),name)
                file.write_bytes(old)
            evidence['4']=['unverified','No source available for verification']
            review.sign(folder,first,self.prompts,'Reviewer',evidence,'The test geometry stayed put.','pass')
            self.assertTrue(review.inspect(folder,first,self.prompts))
            review.sign(folder,first,self.prompts,'Reviewer',{**evidence,'4':['pass','Verified primary source']},'A trace is missing.','fail')
            self.assertTrue(review.inspect(folder,first,self.prompts))


if __name__=='__main__':
    unittest.main(verbosity=2)

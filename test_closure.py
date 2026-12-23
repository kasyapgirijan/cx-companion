import tempfile, subprocess
import json
import runpy
import unittest
from pathlib import Path

module = runpy.run_path('skills/closure-validator/check.py')


class Closure(unittest.TestCase):
    def test_decisions(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        repo = tmp.name
        subprocess.run(['git','init','-q',repo],check=True)
        subprocess.run(['git','-C',repo,'-c','user.name=Test','-c','user.email=test@localhost','commit','-qm','fixture','--allow-empty'],check=True)
        sha = module['git'](repo,'rev-parse','HEAD')
        case = json.loads(Path('cases.example.json').read_text())[0]
        check = lambda c: module['assess'](repo,c)['verdict']
        self.assertEqual(check(case),'HOLD')
        case.update({k:True if v is False else 'evidence' for k,v in case.items() if not v})
        case.update(baseline_scan_id="original",scan_sha=sha,fix_sha=sha,release_sha=sha,result='absent')
        self.assertEqual(check(case),'READY_FOR_HUMAN_REVIEW')
        sast = dict(case,engine='SAST',resolved_tree_ref='',artifact_ref='',advisory_ref='')
        self.assertEqual(check(sast),'READY_FOR_HUMAN_REVIEW')
        self.assertEqual(check(dict(sast,control_ref='')),'HOLD')
        for key in ['resolved_tree_ref','artifact_ref','advisory_ref','regression_ref','baseline_scan_id']:
            with self.subTest(missing=key):
                self.assertEqual(check(dict(case,**{key:' '})),'HOLD')
        self.assertEqual(check(dict(case,scan_id=' Original ')),'HOLD')
        for k,v in [('scan_sha','bad'),('scan_branch','other'),('fix_sha','--help'),
                    ('scope_equivalent',False),('resolved_tree_clear',False),
                    ('independent_review','true'),('result','suppressed'),('result','partial')]:
            with self.subTest(field=k):
                self.assertTrue(check(dict(case,**{k:v})).startswith('HOLD'))

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class Tests(unittest.TestCase):
    def run_report(self, flag, data, expected):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'input'
            path.write_text(data)
            r = subprocess.run([sys.executable,'skills/checkmarx-companion/triage.py',flag,str(path)],
                               capture_output=True,text=True)
            self.assertEqual(r.returncode,expected,r.stderr)
            return json.loads(r.stdout) if r.stdout else None

    def test_sarif(self):
        item = dict(ruleId='R',properties={'security-severity':'9.1'},suppressions=[{}])
        run = dict(tool=dict(driver=dict(name='Demo')),results=[item,item])
        report = self.run_report('--sarif',json.dumps(dict(version='2.1.0',runs=[run])),1)
        self.assertEqual(report['counts'],{'critical':1})
        self.assertEqual(report['groups'][0]['occurrences'],2)

    def test_dependency(self):
        for level,code in [('low',0),('high',1),('unmapped',1)]:
            report = self.run_report('--sca','package,version,advisory,severity,isDirect,manifest\na,1,D,'+level+',false,m',code)
            self.assertEqual(report['groups'][0]['direct'],'false')

    def test_invalid(self):
        for flag in ('--sca','--sarif'):
            self.run_report(flag,'bad',2)

    def test_security_score_precedence(self):
        for score, label, expected in [('9.2','low','critical'),('7.0',None,'high'),
                                        ('3.0','high','high'),('4.0',None,'medium')]:
            props = {'security-severity':score}
            if label:
                props['severity'] = label
            driver = dict(name='Demo',rules=[dict(id='r',properties=props)])
            run = dict(tool=dict(driver=driver),results=[dict(ruleId='r',level='warning')])
            data = json.dumps(dict(version='2.1.0',runs=[run]))
            row = self.run_report('--sarif',data,int(expected!='medium'))['groups'][0]
            self.assertEqual(row['severity'],expected)
            self.assertEqual(row['reported_level'],'warning')

    def test_bad_score(self):
        for score in [True,11,-1,'NaN']:
            item = dict(ruleId='r',level='warning',properties={'security-severity':score})
            run = dict(tool=dict(driver=dict(name='Demo')),results=[item])
            self.run_report('--sarif',json.dumps(dict(version='2.1.0',runs=[run])),2)

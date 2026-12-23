import csv
import json
from pathlib import Path
import runpy
import tempfile
import unittest
from openpyxl import Workbook, load_workbook

m = runpy.run_path('skills/closure-report/report.py')


class Reports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.cases = json.loads(Path('examples/comparison.json').read_text())
        self.issues = m['tickets'](Path('examples/jira.csv'))

    def test_xlsx_roundtrip_and_pdf(self):
        wb = Workbook()
        with open('examples/jira.csv',encoding='utf-8') as f:
            for row in csv.reader(f):
                wb.active.append(row)
        path = self.folder/'dump.xlsx'
        wb.save(path)
        self.assertEqual(m['tickets'](path),self.issues)
        records = m['build'](self.issues,self.cases)
        self.assertEqual([x['Review'] for x,_ in records],['HOLD','REVIEW REMAINING','HOLD'])
        m['pdf'](records,self.folder,'test')
        self.assertTrue((self.folder/'review.pdf').read_bytes().startswith(b'%PDF'))
        records[0][0]['Summary'] = '=1+1'
        m['workbook'](records,self.folder,'test')
        book = load_workbook(self.folder/'review.xlsx')
        self.assertEqual(book['Tickets']['I2'].data_type,'s')
        self.assertEqual(book['Comparison']['E2'].value,self.cases[0]['before']['observed'])
        self.assertEqual(book['Comparison']['F2'].value,self.cases[0]['after']['observed'])
        book.close()

    def test_single_ticket_without_proof(self):
        issues = m['tickets'](Path('examples/jira.csv'),'DEMO-19')
        self.assertEqual(len(issues),1)
        row = m['build'](issues,[])[0][0]
        self.assertEqual(row['Review'],'HOLD')
        self.assertIn('Not documented',row['Recorded reason'])

    def test_mismatch(self):
        for field in ['project','branch','engine','finding','release','scan_id']:
            case = self.cases[1]
            original = case['after'][field]
            case['after'][field] = 'other'
            self.assertEqual(m['compare'](case,None)[0],'HOLD')
            case['after'][field] = original

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            m['build'](self.issues,self.cases*2)

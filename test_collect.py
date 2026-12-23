import json
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

m = runpy.run_path('skills/closure-validator/collect.py')


class Collection(unittest.TestCase):
    def test_modes(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d)/'sample'
            valid = dict(version='2.1.0', runs=[dict(results=[])])
            f.write_text(json.dumps(valid))
            live = Mock(side_effect=OSError('private'))
            def read(mode):
                return m['select'](mode,live,f,m['valid_scan'])[1]
            self.assertEqual(read('file')['source'],'file')
            live.assert_not_called()
            self.assertEqual(read('auto'),dict(source='file',errors=['api OSError']))
            self.assertEqual(read('api')['source'],'missing')
            live.side_effect = None
            live.return_value = valid
            self.assertEqual(read('auto')['source'],'api')
            f.write_text('{}')
            self.assertEqual(read('file')['source'],'missing')

    def test_failed_execution(self):
        self.assertFalse(m['valid_scan'](dict(version='2.1.0',runs=[
            dict(results=[],invocations=[dict(executionSuccessful=False)])])))

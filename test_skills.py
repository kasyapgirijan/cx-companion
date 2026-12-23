"""Project conventions only. Claude runtime behavior needs manual evaluation."""
from pathlib import Path
import re
import unittest


class Skills(unittest.TestCase):
    def test_metadata(self):
        root = Path('skills')
        names = {'false-positive-review','closure-report','closure-summary','closure-validator','sast-review','sca-review','checkmarx-companion'}
        self.assertEqual({p.parent.name for p in root.glob('*/SKILL.md')}, names)
        for name in names:
            with self.subTest(skill=name):
                text = (root/name/'SKILL.md').read_text(encoding='utf-8')
                self.assertTrue(text.startswith('---\n'))
                header, body = text[4:].split('\n---\n',1)
                fields = dict(line.split(': ',1) for line in header.splitlines())
                self.assertEqual(set(fields),{'name','description','argument-hint'})
                self.assertEqual(fields['name'],name)
                self.assertIn('Use for',fields['description'])
                self.assertLessEqual(len(fields['description']),1024)
                self.assertTrue(body.strip())
                self.assertLess(len(body.splitlines()),500)

    def test_helpers_and_local_links(self):
        for skill in Path('skills').glob('*/SKILL.md'):
            for helper in re.findall(r'CLAUDE_SKILL_DIR\}/([\w.-]+)',skill.read_text(encoding='utf-8')):
                self.assertTrue((skill.parent/helper).is_file(),helper)
        for doc in [*Path('.').glob('*.md'),*Path('docs').glob('*.md')]:
            for target in re.findall(r'\]\(([^)#]+)',doc.read_text(encoding='utf-8')):
                if not target.startswith('https://'):
                    self.assertTrue((doc.parent/target).exists(),target)

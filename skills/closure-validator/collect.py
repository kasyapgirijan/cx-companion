"""Collect one Jira issue and two existing Checkmarx reports for review."""
import argparse
import base64
import json
import os
import re
import subprocess
import tempfile
import urllib.request as http
from pathlib import Path
from uuid import UUID


class NoRedirect(http.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def jira(key):
    site = os.environ.get('JIRA_SITE','')
    if not re.fullmatch(r'https://[a-zA-Z0-9-]+\.atlassian\.net',site):
        raise ValueError
    auth = os.environ['JIRA_EMAIL'] + ':' + os.environ['JIRA_TOKEN']
    req = http.Request(site+'/rest/api/3/issue/'+key+
                       '?fields=status,resolution,updated,fixVersions,summary',
                       headers={'Authorization':'Basic '+base64.b64encode(auth.encode()).decode()})
    with http.build_opener(NoRedirect()).open(req,timeout=20) as r:
        return json.load(r)


def scan(scan_id):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['cx','results','show','--scan-id',str(UUID(scan_id)),
                        '--report-format','sarif','--output-name','report','--output-path',d],
                       cwd=d,check=True,timeout=180,stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                       env={k:v for k,v in os.environ.items() if not k.startswith('JIRA_')})
        return json.loads((Path(d)/'report.sarif').read_text(encoding='utf-8-sig'))


def select(mode, live, local, validate):
    errors = []
    for origin in ('api','file'):
        if mode != 'auto' and mode != origin:
            continue
        try:
            data = live() if origin == 'api' else json.loads(local.read_text(encoding='utf-8-sig'))
            if not validate(data):
                raise ValueError
            return data, dict(source=origin,errors=errors)
        except (KeyError,TypeError,ValueError,OSError,AttributeError,subprocess.SubprocessError) as exc:
            errors.append(origin+' '+type(exc).__name__)
    return None, dict(source='missing',errors=errors)


def valid_scan(doc):
    return (doc.get('version')=='2.1.0' and isinstance(doc.get('runs'),list)
            and bool(doc['runs']) and all(isinstance(run.get('results'),list)
            and not any(i.get('executionSuccessful') is False for i in run.get('invocations',[]))
            for run in doc['runs']))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('ticket')
    p.add_argument('folder',type=Path,help='private folder containing fallback files')
    p.add_argument('output',type=Path,help='new private directory')
    p.add_argument('--jira',choices=['connector','auto','api','file'],default='connector')
    p.add_argument('--cx',choices=['auto','api','file'],default='file')
    p.add_argument('--baseline')
    p.add_argument('--retest')
    a = p.parse_args()
    if not re.fullmatch('[A-Z][A-Z0-9_]*-[0-9]+',a.ticket):
        p.error('Expected Jira key')
    a.output.mkdir(mode=0o700)
    sources = {}
    def save(name,mode,live,valid):
        doc,info = select(mode,live,a.folder/name,valid)
        sources[name] = info
        if doc is not None:
            (a.output/name).write_text(json.dumps(doc),encoding='utf-8')
    if a.jira == 'connector':
        sources['jira.json'] = dict(source='verify_in_claude',errors=[])
    else:
        save('jira.json',a.jira,lambda:jira(a.ticket),
             lambda d:d['key']==a.ticket and bool(d['fields']['status']['name']))
    for role in ('baseline','retest'):
        sid = getattr(a,role)
        save(role+'.sarif',a.cx,lambda:scan(sid),valid_scan)
    report = dict(ticket=a.ticket,requested_ids=[a.baseline,a.retest],sources=sources,
                  status='EVIDENCE_REVIEW_REQUIRED')
    output = json.dumps(report,indent=2)
    (a.output/'sources.json').write_text(output,encoding='utf-8')
    print(output)
    return int(any(s['source']=='missing' for s in sources.values()))


if __name__=='__main__':
    raise SystemExit(main())

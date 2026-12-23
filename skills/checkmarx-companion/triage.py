"""Offline review of existing SARIF and dependency findings."""
import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

LEVELS = ['critical','high','medium','low','info']


def severity(value):
    s = str(value).strip().lower()
    return {'warning':'medium','note':'info','informational':'info'}.get(
        s, s if s in LEVELS else 'unknown')


def sarif(doc):
    if doc['version'] != '2.1.0' or not doc['runs']:
        raise ValueError('Expected nonempty SARIF 2.1.0 runs')
    for run in doc['runs']:
        if any(i.get('executionSuccessful') is False for i in run.get('invocations', [])):
            raise ValueError('Scanner reported failed execution')
        driver = run['tool']['driver']
        rules = {r['id']:r for r in driver.get('rules', [])}
        for item in run['results']:
            rid = item.get('ruleId') or driver['rules'][item['ruleIndex']]['id']
            props = {**rules.get(rid,{}).get('properties',{}), **item.get('properties',{})}
            level = severity(props.get('severity'))
            if 'security-severity' in props:
                raw = props['security-severity']
                if isinstance(raw, bool):
                    raise ValueError('Invalid security score')
                score = float(raw)
                if not 0 <= score <= 10:
                    raise ValueError('Invalid security score')
                numeric = ('critical' if score >= 9 else 'high' if score >= 7 else
                           'medium' if score >= 4 else 'low' if score else 'info')
                if level == 'unknown' or LEVELS.index(numeric) < LEVELS.index(level):
                    level = numeric
            elif 'severity' not in props:
                level = severity(item.get('level'))
            locations = []
            for loc in item.get('locations',[]):
                ph = loc.get('physicalLocation',{})
                locations.append([ph.get('artifactLocation',{}).get('uri',''),
                                  ph.get('region',{}).get('startLine',0)])
            yield dict(engine=driver['name'], rule=rid, severity=level,
                       reported_severity=props.get('severity'), security_score=props.get('security-severity'),
                       reported_level=item.get('level'),
                       locations=locations, fingerprint=item.get('partialFingerprints',{}),
                       baseline=item.get('baselineState','unknown'),
                       suppression=bool(item.get('suppressions')), occurrences=1)


def dependencies(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        required = {'package','version','advisory','severity','isDirect','manifest'}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError('Missing SCA columns')
        for row in reader:
            if not all((row[k] or '').strip() for k in required - {'isDirect','severity'}):
                raise ValueError('Incomplete dependency identity')
            direct = (row['isDirect'] or '').strip().lower()
            if direct not in ('true','false','','unknown'):
                raise ValueError('Invalid isDirect')
            yield dict(engine='SCA', package=row['package'], version=row['version'],
                       rule=row['advisory'], severity=severity(row['severity']),
                       direct=direct or 'unknown', manifest=row['manifest'],
                       fix=row.get('fixedVersion') or '', license=row.get('license') or '',
                       occurrences=1)


def review(rows, threshold):
    groups = {}
    for row in rows:
        key = hashlib.sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()
        if key in groups:
            groups[key]['occurrences'] += 1
        else:
            groups[key] = dict(row, group=key)
    entries = list(groups.values())
    counts = Counter(r['severity'] for r in entries)
    hold = bool(counts['unknown'] or any(counts[s] for s in LEVELS[:LEVELS.index(threshold)+1]))
    return dict(decision='review' if hold else 'below_threshold', threshold=threshold,
                counts=dict(counts), groups=entries)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--sarif',type=Path)
    p.add_argument('--sca',type=Path)
    p.add_argument('--threshold',choices=LEVELS,default='high')
    args = p.parse_args()
    if not (args.sarif or args.sca):
        p.error('Supply --sarif or --sca')
    try:
        rows = []
        if args.sarif:
            rows.extend(sarif(json.loads(args.sarif.read_text(encoding='utf-8-sig'))))
        if args.sca:
            rows.extend(dependencies(args.sca))
        result = review(rows,args.threshold)
    except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError,csv.Error):
        p.error('Cannot process input. Check scan completion, format and required fields.')
    print(json.dumps(result,indent=2))
    return int(result['decision']=='review')


if __name__ == '__main__':
    sys.exit(main())

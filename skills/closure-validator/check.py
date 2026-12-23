"""Compare analyst-recorded evidence with local Git history. No scanner/API calls."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path


def git(repo, *args):
    proc = subprocess.run(['git','--no-replace-objects','-C',str(repo),*args],
                          capture_output=True, text=True, check=True,
                          env=dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_ALLOW_PROTOCOL='',
                                   GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0'))
    return proc.stdout.strip()


def assess(repo, case):
    reasons = []
    target = git(repo,'rev-parse','--verify','HEAD^{commit}')
    required = ('ticket','finding','project','branch','scan_id','baseline_ref',
                  'fix_ref','retest_ref','review_ref','baseline_scan_id','regression_ref')
    if case.get('engine') == 'SAST':
        required += ('control_ref',)
    elif case.get('engine') == 'SCA':
        required += ('resolved_tree_ref','artifact_ref','advisory_ref')
    for field in required:
        if not isinstance(case.get(field),str) or not case[field].strip():
            reasons.append('Missing '+field)
    if str(case.get('baseline_scan_id')).strip().casefold() == str(case.get('scan_id')).strip().casefold():
        reasons.append('Baseline and retest need distinct scan IDs')
    if case.get('engine') not in ('SAST','SCA'):
        reasons.append('Unknown engine')
    if case.get('release_sha') != target or case.get('scan_sha') != target:
        reasons.append('Release, local HEAD and retest must match')
    if not case.get('branch') or case.get('scan_branch') != case.get('branch'):
        reasons.append('Retest branch mismatch')
    fix = case.get('fix_sha')
    if not isinstance(fix,str) or not re.fullmatch('[0-9a-f]{'+str(len(target))+'}',fix):
        reasons.append('Missing full fix SHA')
    else:
        try:
            git(repo,'merge-base','--is-ancestor',fix,target)
        except subprocess.CalledProcessError:
            reasons.append('Fix ancestry unconfirmed. Check shallow history or backport evidence')
    for flag in ('mapping_verified','scope_equivalent','scan_complete','fix_still_present',
                 'regression_passed','independent_review'):
        if case.get(flag) is not True:
            reasons.append('Unconfirmed '+flag)
    if case.get('engine') == 'SCA' and case.get('resolved_tree_clear') is not True:
        reasons.append('Resolved dependency evidence incomplete')
    result = case.get('result')
    if result != 'absent':
        reasons.append('Retest does not establish absence')
    verdict = 'HOLD' if reasons else 'READY_FOR_HUMAN_REVIEW'
    if result in ('present','partial','suppressed','exception','false_positive'):
        verdict = 'HOLD_' + result.upper()
    return dict(ticket=case.get('ticket'),finding=case.get('finding'),head=target,
                engine=case.get('engine'), branch=case.get('branch'),
                verdict=verdict,reasons=reasons)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('repo',type=Path)
    parser.add_argument('cases',type=Path)
    args = parser.parse_args()
    try:
        cases = json.loads(args.cases.read_text(encoding='utf-8-sig'))
        if not isinstance(cases,list) or not cases or not all(isinstance(c,dict) for c in cases):
            raise ValueError
        reports = [assess(args.repo,c) for c in cases]
    except (ValueError, OSError, subprocess.CalledProcessError):
        parser.error('Invalid case list or unavailable local Git history')
    print(json.dumps(reports,indent=2))
    raise SystemExit(int(any(r['reasons'] for r in reports)))

"""Local Jira closure reporting. No network or ticket writes."""
import argparse
import csv
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import runpy
from xml.sax.saxutils import escape

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

ASSESS = runpy.run_path(str(Path(__file__).resolve().parents[1]/'closure-validator'/'check.py'))['assess']
NAVY, TEAL, GOLD = '16324B', '006E65', '9D490D'
KEY = re.compile(r'[A-Z][A-Z0-9_]*-[0-9]+')


def clean(value):
    if value is None:
        return ''
    return ' '.join(str(value).split())


def header(value):
    return re.sub('[^a-z0-9]', '', clean(value).lower())


def rows(path):
    if path.suffix.lower() == '.xlsx':
        book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
        try:
            for row in book.worksheets[0].iter_rows():
                if any(c.data_type == 'f' for c in row):
                    raise ValueError('Provide a values-only Jira export')
                yield [c.value for c in row]
        finally:
            book.close()
    elif path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as stream:
            yield from csv.reader(stream)
    else:
        raise ValueError('Expected .xlsx or .csv')


def tickets(path, selected=None):
    data = rows(path)
    names = [header(x) for x in next(data, [])]
    if 'issuekey' not in names or len(set(names)) != len(names):
        raise ValueError('Expected unique headers including Issue key')
    found = {}
    for line, row in enumerate(data, 2):
        if not any(clean(v) for v in row):
            continue
        item = dict(zip(names, map(clean, row)))
        key = item.get('issuekey','').upper()
        if not KEY.fullmatch(key) or key in found:
            raise ValueError(f'Invalid or duplicate ticket on row {line}')
        if selected and key != selected.upper():
            continue
        found[key] = dict(item, source=str(line))
    if not found:
        raise ValueError('No matching tickets')
    return found


def compare(c, repo):
    before, after = c.get('before',{}), c.get('after',{})
    gaps = []
    for field in ('project','engine','finding','branch','release'):
        if not clean(c.get(field)) or not (before.get(field)==after.get(field)==c.get(field)):
            gaps.append(field)
    for obs, field in [(before,'baseline_scan_id'),(after,'scan_id')]:
        if not clean(c.get(field)) or obs.get('scan_id') != c.get(field):
            gaps.append(field)
    if c.get('scope_equivalent') is not True or c.get('mapping_verified') is not True:
        gaps.append('mapping or scope')
    if c.get('scan_complete') is not True or c.get('branch') != c.get('scan_branch'):
        gaps.append('scan coverage or branch')
    if clean(c.get('baseline_scan_id')).casefold()==clean(c.get('scan_id')).casefold():
        gaps.append('distinct scans')
    if gaps:
        return 'HOLD', 'Comparison blocked. Check '+', '.join(gaps)
    result = c.get('result')
    if result in ('present','partial'):
        return 'REVIEW REMAINING', 'Retest records '+result+'. Review unresolved instances.'
    if result in ('suppressed','exception','false_positive'):
        return 'EXCEPTION REVIEW', 'Disposition requires separate approval. Recorded as '+result+'.'
    missing = [k for k in ('expected','proof_ref','fix_ref','baseline_ref','retest_ref') if not clean(c.get(k))]
    if not clean(before.get('observed')) or not clean(after.get('observed')):
        missing.append('paired observations')
    if result != 'absent':
        missing.append('conclusive retest')
    if missing:
        return 'HOLD','Missing '+', '.join(missing)
    if not repo:
        return 'HOLD','Release checkout required for Git checks.'
    assessment = ASSESS(repo,c)
    if assessment['reasons']:
        return 'HOLD',' / '.join(assessment['reasons'])
    return 'REVIEW READY','Reported absence, evidence fields and local Git checks support human review.'


def build(issues, cases, repo=None, selected=None):
    grouped = defaultdict(list)
    seen = set()
    for case in cases:
        key = case['ticket']
        if selected and key != selected.upper():
            continue
        if key not in issues:
            raise ValueError('Unmatched ticket in case file')
        identity = tuple(case.get(k) for k in ('ticket','project','engine','finding','branch','release'))
        if identity in seen:
            raise ValueError('Duplicate finding on the same branch and release')
        seen.add(identity)
        grouped[key].append(case)
    output = []
    for key, issue in issues.items():
        details = []
        for c in grouped[key]:
            status, why = compare(c,repo)
            versions = [v.strip() for v in re.split('[,;]',issue.get('fixversions','')) if v.strip()]
            if versions and c.get('release') not in versions:
                status,why = 'HOLD','Case release does not match Jira fix versions.'
            d = {'Ticket':key, 'Review':status, 'Reason':why}
            for field in ('project','engine','finding','branch','release','baseline_scan_id','scan_id',
                          'expected','fix_ref','proof_ref','baseline_ref','retest_ref','release_sha',
                          'regression_ref','review_ref','control_ref','advisory_ref','resolved_tree_ref','artifact_ref'):
                d[field] = clean(c.get(field))
            for side in ('before','after'):
                d[side] = clean(c.get(side,{}).get('observed'))
            details.append(d)
        statuses = Counter(d['Review'] for d in details)
        status = next((x for x in ('REVIEW REMAINING','HOLD','EXCEPTION REVIEW','REVIEW READY') if statuses[x]),'HOLD')
        reason = ' / '.join(dict.fromkeys(d['Reason'] for d in details)) or 'No matched case. Supply baseline, fix and retest evidence.'
        versions = {v.strip() for v in re.split('[,;]',issue.get('fixversions','')) if v.strip()}
        missing = versions - {d['release'] for d in details}
        if missing:
            status = 'HOLD'
            reason += ' Missing release evidence for '+', '.join(sorted(missing))+'.'
        if status == 'REVIEW READY' and any(c.get('all_instances_verified') is not True for c in grouped[key]):
            status, reason = 'HOLD','Reconcile all original findings before ticket review.'
        if not versions and status == 'REVIEW READY':
            status, reason = 'HOLD','Confirm target release mapping in Jira.'
        rationale = issue.get('closurereason') or issue.get('resolutionreason') or 'Not documented in supplied Jira fields'
        overview = {'Ticket':key,'Review':status,'Jira status':issue.get('status'),'Resolution':issue.get('resolution'),
                    'Recorded reason':rationale,'Review explanation':reason,'Severity':issue.get('severity'),
                    'Fix versions':issue.get('fixversions'),'Summary':issue.get('summary'),
                    'Resolution date':issue.get('resolutiondate') or issue.get('jiraresolutionat'),
                    'Next version status':issue.get('securitystatusnextversion'),'Source row':issue['source'],
                    'Jira draft':f'{key} | {status}. {reason} Security sign-off pending.'}
        output.append((overview,details))
    return output


def workbook(records, folder, stamp):
    book = Workbook()
    book.remove(book.active)
    def sheet(name, data):
        ws = book.create_sheet(name)
        ws.sheet_view.showGridLines = False
        ws.freeze_panes = 'B2'
        for i, values in enumerate([list(data[0])] + [list(d.values()) for d in data],1):
            height = 1
            for j, value in enumerate(values,1):
                col = list(data[0])[j-1]
                width = 52 if col in ('Reason','Summary','Recorded reason','Review explanation','Jira draft','before','after','expected') else 24
                ws.column_dimensions[get_column_letter(j)].width = width
                value = value if isinstance(value,int) else clean(value) or 'Missing'
                if len(str(value)) > 32767:
                    raise ValueError('Field exceeds Excel cell limit')
                cell = ws.cell(i,j,value)
                if isinstance(value,str):
                    cell.data_type = 's'
                dark = i==1 or col=='Review'
                fill = NAVY if i==1 else (TEAL if value=='REVIEW READY' else GOLD) if dark else ('EFF5F7' if i%2==0 else 'FFFFFF')
                cell.fill = PatternFill('solid',fgColor=fill)
                cell.font = Font(name='Calibri',size=11,bold=dark,color='FFFFFF' if dark else NAVY)
                cell.alignment = Alignment(wrap_text=True,vertical='center')
                height = max(height,len(str(value))//(width-6)+1)
            ws.row_dimensions[i].height = min(405,18*height+16)
        ws.auto_filter.ref = ws.dimensions
    counts = Counter(x['Review'] for x,_ in records)
    sheet('Overview',[{'Review':k,'Tickets':v,'Generated UTC':stamp,'Approval':'Human review required'} for k,v in counts.items()])
    sheet('Tickets',[x for x,_ in records])
    details = [d for _,ds in records for d in ds]
    if details:
        fields = ('Ticket','finding','release','expected','before','after','proof_ref','Review','Reason')
        sheet('Comparison',[{k:d[k] for k in fields} for d in details])
        sheet('Evidence',details)
    sheet('Jira drafts',[{'Ticket':x['Ticket'],'Jira draft':x['Jira draft']} for x,_ in records])
    book.save(folder/'review.xlsx')


def pdf(records, folder, stamp):
    story = []
    def para(value, size=10, color=NAVY, bold=False):
        return Paragraph(escape(clean(value) or 'Missing'), ParagraphStyle('text',fontName='Helvetica-Bold' if bold else 'Helvetica',
                         fontSize=size,leading=size*1.35,textColor=colors.HexColor('#'+color),spaceAfter=5))
    def label(title,value):
        story.extend([para(title,9,TEAL,True),para(value),Spacer(1,4)])
    def footer(canvas,doc):
        canvas.setFont('Helvetica',8)
        canvas.drawString(42,25,'CX COMPANION    /    SECURITY REVIEW     '+stamp)
        canvas.drawRightString(A4[0]-42,25,str(doc.page))
    counts = Counter(x['Review'] for x,_ in records)
    story.extend([para('SECURITY ASSURANCE    /    JIRA',10,TEAL,True),para('Closure review',25,NAVY,True),
                  para(f'{len(records)} tickets reviewed. Human approval required.',12)])
    for k,v in counts.items():
        story.append(para(f'{k}     {v}',11,TEAL if k=='REVIEW READY' else GOLD,True))
    story.append(Spacer(1,12))
    for i,(x,details) in enumerate(records):
        if i:
            story.append(PageBreak())
        story.extend([para(x['Ticket']+'    /    '+x['Review'],15,NAVY,True),para(x['Summary'],12)])
        label('Jira record', ' | '.join(clean(x[k]) or 'Missing' for k in ('Jira status','Resolution','Resolution date','Fix versions','Severity'))+' | Source row '+x['Source row'])
        label('Next version status',x['Next version status'])
        label('Recorded closure reason',x['Recorded reason'])
        label('Security review',x['Review explanation'])
        if not details:
            label('Proof of correction','Missing. No paired evidence supplied.')
        for d in details:
            story.append(para(' / '.join(d[k] or 'Unknown' for k in ('project','engine','finding','branch','release')),11,TEAL,True))
            story.append(para(d['Review']+' | '+d['Reason']))
            label('Expected behavior',d['expected'])
            if d['Reason'].startswith('Comparison blocked'):
                story.append(para('Unmatched records. Do not infer a change from this pair.',10,GOLD,True))
            pair = [[para(t,10,'FFFFFF',True) for t in ('Baseline','Retest')],
                    [para(' | '.join(v or 'Missing' for v in (d['baseline_scan_id'],d['before'],d['baseline_ref']))),
                     para(' | '.join(v or 'Missing' for v in (d['scan_id'],d['after'],d['retest_ref'])))]]
            table = Table(pair,colWidths=[250,250],repeatRows=1,splitInRow=1)
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#'+NAVY)),
                                      ('BACKGROUND',(0,1),(-1,-1),colors.HexColor('#EFF5F7')),
                                      ('VALIGN',(0,0),(-1,-1),'TOP')]))
            story.extend([table,Spacer(1,9)])
            label('Proof of correction / supplied reference',d['proof_ref'])
            for name in ('fix_ref','release_sha','regression_ref','review_ref','control_ref','advisory_ref','resolved_tree_ref','artifact_ref'):
                if d[name]:
                    story.append(para(name.replace('_',' ')+'    '+d[name],9))
        label('Draft Jira comment',x['Jira draft'])
    SimpleDocTemplate(str(folder/'review.pdf'),pagesize=A4,leftMargin=42,rightMargin=42,topMargin=36,bottomMargin=46,
                      title='Closure review').build(story,onFirstPage=footer,onLaterPages=footer)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('dump',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--ticket')
    p.add_argument('--cases',type=Path)
    p.add_argument('--repo',type=Path)
    a = p.parse_args()
    cases = json.loads(a.cases.read_text(encoding='utf-8-sig')) if a.cases else []
    if not isinstance(cases,list):
        p.error('Expected case array')
    records = build(tickets(a.dump,a.ticket),cases,a.repo,a.ticket)
    stamp = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    a.output.mkdir(mode=0o700)
    workbook(records,a.output,stamp)
    pdf(records,a.output,stamp)
    print(f'{len(records)} tickets exported. No approvals issued.')


if __name__ == '__main__':
    main()

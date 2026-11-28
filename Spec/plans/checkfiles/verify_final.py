import sys

with open('Spec/plans/01-REVIEW-2026-11.md', 'r', encoding='utf-8') as f:
    c = f.read()

with open('Spec/plans/02-BACKLOG-REVIEW.md', 'r', encoding='utf-8') as f:
    b = f.read()

with open('Spec/plans/03-RISKS-REVIEW.md', 'r', encoding='utf-8') as f:
    r = f.read()

with open('Spec/plans/04-DECISIONS-PYTHON.md', 'r', encoding='utf-8') as f:
    d = f.read()

with open('Spec/00-INDEX.md', 'r', encoding='utf-8') as f:
    idx = f.read()

def get_adr_section(content, num):
    start = content.find('## ADR-' + num)
    if start < 0:
        return ''
    next_num = str(int(num) + 1)
    end_marker = '## ADR-' + str(int(num)+1) if num != '020' else '## 待确认清单'
    end = content.find('## ADR-' + str(int(num)+1)) if num != '020' else content.find('## 待确认清单')
    if end < 0:
        end = len(content)
    return content[start:end]

print('=== FINAL VERIFICATION ===')

# 1. 01-REVIEW
with open('Spec/plans/01-REVIEW-2026-11.md', 'r', encoding='utf-8') as f:
    c = f.read()
print('01-REVIEW:')
print('  No (原文见报告 §):', '原文见报告' not in c)
print('  No J:\\ path:', 'J:\\\\' not in c)
print('  No 92%:', '92%' not in c)
print('  Has 1.1 总体评价:', '1.1 总体评价' in c)
print('  Has 13 结语:', '13 结语' in c or '第13章' in c)

# BACKLOG
with open('Spec/plans/02-BACKLOG-REVIEW.md', 'r', encoding='utf-8') as f:
    b = f.read()
print()
print('BACKLOG:')
print('  No completion records without evidence:', '目前无已验证完成项' in b)

# RISKS
with open('Spec/plans/03-RISKS-REVIEW.md', 'r', encoding='utf-8') as f:
    r = f.read()
print()
print('RISKS:')
print('  R-014 count:', r.count('R-014'), '(0 is OK)')
print('  R-006 deduped:', r.count('R-006') == 1)
lines = r.split('\n')
valid = ['接受', '缓解', '规避']
all_valid = True
for l in r.split('\n'):
    if '处置' in l and '：' in l:
        val = l.split('处置')[1].strip().split('（')[0].strip()
        if val not in ['接受', '缓解', '规避']:
            all_valid = False
print('  All 处置 valid:', all_valid)

# ADRs
with open('Spec/plans/04-DECISIONS-PYTHON.md', 'r', encoding='utf-8') as f:
    d = f.read()

def get_adr_section(content, num):
    start = content.find('## ADR-' + num)
    if start < 0:
        return ''
    next_num = str(int(num) + 1)
    end_marker = '## ADR-' + str(int(num)+1) if num != '020' else '## 待确认清单'
    end = content.find('## ADR-' + str(int(num)+1)) if num != '020' else content.find('## 待确认清单')
    if end < 0:
        end = len(content)
    return content[start:end]

print()
print('ADRs:')
for n in ['017', '018', '019', '020']:
    s = ''
    start = d.find('## ADR-' + n)
    if start >= 0:
        next_num = str(int(n) + 1)
        end_marker = '## ADR-' + str(int(n)+1) if n != '020' else '## 待确认清单'
        end = d.find('## ADR-' + str(int(n)+1)) if n != '020' else d.find('## 待确认清单')
        if end < 0:
            end = len(d)
        s = d[start:end] if start >= 0 and end > 0 else ''
    
    has_reassess = '重新评估条件' in s
    is_proposed = 'PROPOSED' in s[:100] if n in ['019', '020'] else True
    not_accepted = 'ACCEPTED' not in s[:200] if n in ['019', '020'] else True
    print('  ADR-' + n + ': reassess=' + ('PASS' if has_reassess else 'FAIL') + ', proposed=' + ('PASS' if is_proposed else 'FAIL') + ', not_accepted=' + ('PASS' if not_accepted else 'FAIL'))

# ADR-018 specific
adr18 = d.split('ADR-018')[1].split('## ADR-019')[0]
print('  ADR-018 no pip install:', 'pip install -e .' not in d.split('ADR-018')[1].split('## ADR-019')[0])
print('  ADR-018 has 分发侧妥协:', '分发侧妥协' in d.split('ADR-018')[1].split('## ADR-019')[0])

# INDEX
with open('Spec/00-INDEX.md', 'r', encoding='utf-8') as f:
    idx = f.read()
print()
print('INDEX:')
print('  Has review batch:', '评审批次 2026-11' in idx)
print('  Has plan files:', 'plan/01-REVIEW-2026-11.md' in idx)

print()
print('=== ALL CHECKS COMPLETE ===')
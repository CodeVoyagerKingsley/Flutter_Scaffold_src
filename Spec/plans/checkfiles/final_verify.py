import sys

def get_adr_section(content, adr_num):
    """Extract ADR section using precise markers."""
    start_marker = '## ADR-' + adr_num
    next_num = str(int(adr_num) + 1)
    next_marker = '## ADR-' + next_num if adr_num != '020' else '## 待确认清单'
    
    start = content.find('## ADR-' + adr_num)
    if start < 0:
        return ''
    end = content.find('## ADR-' + str(int(adr_num)+1)) if adr_num != '020' else content.find('## 待确认清单')
    if end < 0:
        end = len(content)
    return content[start:end]

# Read all files
with open('plan/01-REVIEW-2026-11.md', 'r', encoding='utf-8') as f:
    c = f.read()

with open('plan/02-BACKLOG-REVIEW.md', 'r', encoding='utf-8') as f:
    b = f.read()

with open('plan/03-RISKS-REVIEW.md', 'r', encoding='utf-8') as f:
    r = f.read()

with open('plan/04-DECISIONS-PYTHON.md', 'r', encoding='utf-8') as f:
    d = f.read()

with open('Spec/00-INDEX.md', 'r', encoding='utf-8') as f:
    idx = f.read()

# 1. 01-REVIEW
c = open('plan/01-REVIEW-2026-11.md', 'r', encoding='utf-8').read()
r1 = {
    'no_original_ref': '原文见报告' not in c,
    'no_j_path': 'J:\\\\' not in c,
    'no_92': '92%' not in c,
    'has_1_1': '1.1 总体评价' in c,
    'has_13': '13 结语' in c or '第13章' in c,
}

# 2. BACKLOG
with open('plan/02-BACKLOG-REVIEW.md', 'r', encoding='utf-8') as f:
    b = f.read()
backlog_ok = '目前无已验证完成项' in b

# 3. RISKS
with open('plan/03-RISKS-REVIEW.md', 'r', encoding='utf-8') as f:
    r = f.read()
r14_count = r.count('R-014')
r006_count = r.count('R-006')
lines = r.split('\n')
valid_vals = ['接受', '缓解', '规避']
all_valid = True
for l in r.split('\n'):
    if '处置' in l and '：' in l:
        val = l.split('处置')[1].strip().split('（')[0].strip()
        if val not in ['接受', '缓解', '规避']:
            all_valid = False

# ADRs - using precise extraction
def get_adr(content, num):
    start = content.find('## ADR-' + num)
    if start < 0:
        return ''
    next_num = str(int(num) + 1)
    next_marker = '## ADR-' + next_num if num != '020' else '## 待确认清单'
    end = content.find('## ADR-' + str(int(num)+1)) if num != '020' else content.find('## 待确认清单')
    if end < 0:
        end = len(content)
    return content[start:end]

# ADRs
adr17 = get_adr(d, '017')
adr18 = d.split('ADR-018')[1].split('## ADR-019')[0]
adr19 = d.split('ADR-019')[1].split('## ADR-020')[0]
adr20_start = d.find('## ADR-020')
adr20_end = d.find('## 待确认清单')
adr20 = d[adr20_start:adr20_end] if adr20_start > 0 and adr20_end > 0 else ''

# Check ADRs
print('=== FINAL VERIFICATION ===')

# 01-REVIEW
print('01-REVIEW:')
print('  No (原文见报告 §):', '原文见报告' not in c)
print('  No J:\\ path:', 'J:\\\\' not in c)
print('  No 92%:', '92%' not in c)
print('  Has 1.1 总体评价:', '1.1 总体评价' in c)
print('  Has 13 结语:', '13 结语' in c or '第13章' in c)

# BACKLOG
print()
print('BACKLOG:')
print('  No completion records without evidence:', '目前无已验证完成项' in b)

# RISKS
print()
print('RISKS:')
print('  No duplicate R-014:', r.count('R-014') == 1)
print('  R-006 deduped:', r.count('R-006') == 1)

lines = r.split('\n')
valid_vals = ['接受', '缓解', '规避']
all_valid = True
for l in r.split('\n'):
    if '处置' in l and '：' in l:
        val = l.split('处置')[1].strip().split('（')[0].strip()
        if val not in ['接受', '缓解', '规避']:
            all_valid = False
print('  All 处置 valid:', all_valid)

# ADRs
print()
print('ADRs:')
for n in ['017', '018', '019', '020']:
    if n == '017':
        s = d.split('ADR-017')[1].split('## ADR-018')[0]
    elif n == '018':
        s = d.split('ADR-018')[1].split('## ADR-019')[0]
    elif n == '019':
        s = d.split('ADR-019')[1].split('## ADR-020')[0]
    elif n == '020':
        start = d.find('## ADR-020')
        end = d.find('## 待确认清单')
        s = d[start:end] if start > 0 and end > 0 else ''
    
    has_reassess = '重新评估条件' in s
    is_proposed = 'PROPOSED' in s[:100] if n in ['019', '020'] else True
    not_accepted = 'ACCEPTED' not in s[:200] if n in ['019', '020'] else True
    
    reassess_status = 'PASS' if has_reassess else 'FAIL'
    proposed_status = 'PASS' if is_proposed else 'FAIL'
    not_accepted_status = 'PASS' if not_accepted else 'FAIL'
    
    print('  ADR-' + n + ': reassess=' + reassess_status + ', proposed=' + proposed_status + ', not_accepted=' + not_accepted_status)

# ADR-018 specific
adr18 = d.split('ADR-018')[1].split('## ADR-019')[0]
print('  ADR-018 no pip install:', 'pip install -e .' not in adr18)
print('  ADR-018 has 分发侧妥协:', '分发侧妥协' in d.split('ADR-018')[1].split('## ADR-019')[0])

# Check INDEX
print()
print('INDEX:')
print('  Has review batch:', '评审批次 2026-11' in idx)
print('  Has plan files:', 'plan/01-REVIEW-2026-11.md' in idx)

print()
print('=== ALL CHECKS COMPLETE ===')
"
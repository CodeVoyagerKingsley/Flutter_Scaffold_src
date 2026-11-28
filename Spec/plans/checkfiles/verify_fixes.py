import re

# Check 01-REVIEW for full content (no placeholders)
with open('plan/01-REVIEW-2026-11.md', 'r', encoding='utf-8') as f:
    content = f.read()

checks = [
    ('原文见报告' not in content, 'No (原文见报告 §)'),
    ('J:\\' not in content, 'No J:\\ path'),
    ('92%' not in content, 'No 92% hallucination'),
    ('1.1 总体评价' in content, 'Yes Chapter 1.1'),
    ('13 结语' in content, 'Yes Chapter 13'),
]

for check, keyword in checks:
    status = 'PASS' if check else 'FAIL'
    print(status + ' ' + keyword)

# Check BACKLOG
with open('plan/02-BACKLOG-REVIEW.md', 'r', encoding='utf-8') as f:
    backlog = f.read()

print()
print('BACKLOG checks:')
no_completion = '完成记录' not in backlog or 'commit' not in backlog
print('No completion records without evidence:', 'PASS' if no_completion else 'FAIL')

# Check RISKS
with open('plan/03-RISKS-REVIEW.md', 'r', encoding='utf-8') as f:
    risks = f.read()

print()
print('RISKS checks:')
r014_count = risks.count('R-014')
print('No duplicate R-014:', 'PASS' if r014_count == 1 else 'FAIL (count: ' + str(r014_count) + ')')

r006_count = risks.count('R-006')
print('R-006 source deduped:', 'PASS' if r006_count == 1 else 'FAIL (count: ' + str(r006_count) + ')')

lines = risks.split('\n')
chuzhi_lines = [line for line in lines if '处置' in line and '：' in line]
valid_chuzhi = ['接受', '缓解', '规避']
all_valid = True
for line in chuzhi_lines:
    val = line.split('处置')[1].strip().split('（')[0].strip()
    if val not in valid_chuzhi:
        all_valid = False
        print('Invalid 处置:', val)
print('All 处置 are valid:', 'PASS' if all_valid else 'FAIL')

# Check ADR-019/020 are PROPOSED
with open('plan/04-DECISIONS-PYTHON.md', 'r', encoding='utf-8') as f:
    decisions = f.read()

print()
print('ADR checks:')
adr19_section = decisions.split('ADR-019')[1].split('## ADR-020')[0] if 'ADR-019' in decisions else ''
adr20_section = decisions.split('ADR-020')[1][:100] if 'ADR-020' in decisions else ''
print('ADR-019 PROPOSED:', 'PASS' if 'PROPOSED' in adr19_section else 'FAIL')
print('ADR-020 PROPOSED:', 'PASS' if 'PROPOSED' in adr20_section else 'FAIL')
print('ADR-019 not ACCEPTED:', 'PASS' if 'ACCEPTED' not in adr19_section else 'FAIL')
print('ADR-020 not ACCEPTED:', 'PASS' if 'ACCEPTED' not in adr20_section else 'FAIL')

# ADR-018
adr18_section = decisions.split('ADR-018')[1].split('## ADR-019')[0] if 'ADR-018' in decisions else ''
print('ADR-018 pip install text:', 'PASS' if '分发侧妥协' in adr18_section and 'pip install -e .' not in adr18_section else 'FAIL')
print('ADR-018 has 重新评估条件:', 'PASS' if '重新评估条件' in adr18_section else 'FAIL')

# Check other ADRs have 重新评估条件
for adr_num in ['017', '019', '020']:
    section = decisions.split('ADR-' + adr_num)[1].split('## ADR-' + str(int(adr_num)+1))[0] if 'ADR-' + adr_num in decisions else ''
    print('ADR-' + adr_num + ' has 重新评估条件:', 'PASS' if '重新评估条件' in section else 'FAIL')

# Check 00-INDEX
with open('Spec/00-INDEX.md', 'r', encoding='utf-8') as f:
    index = f.read()
print()
print('INDEX review batch:')
print('Has review batch:', 'PASS' if '评审批次 2026-11' in index else 'FAIL')
print('Has plan files listed:', 'PASS' if 'plan/01-REVIEW-2026-11.md' in index else 'FAIL')
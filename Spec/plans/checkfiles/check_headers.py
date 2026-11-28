with open('Spec/plans/04-DECISIONS-PYTHON.md', 'r', encoding='utf-8') as f:
    d = f.read()

import re

# Check ADR headers
matches = list(re.finditer(r'^\s*#{2,3}\s+ADR-\d+:', d, re.MULTILINE))
with open('header_check.txt', 'w', encoding='utf-8') as out:
    for m in re.finditer(r'^\s*#{2,3}\s+ADR-\d+:', d, re.MULTILINE):
        start = m.start()
        end = min(len(d), m.end()+80)
        out.write('Found at ' + str(m.start()) + ': ' + d[start:m.end()+50] + '\n')

    # Test the split
    blocks = re.split(r'(?=^\s*#{2,3}\s+ADR-\d+:)', d, flags=re.M)
    with open('adr_check.txt', 'w', encoding='utf-8') as out:
        out.write('Number of blocks: ' + str(len(blocks)) + '\n')
        for i, b in enumerate(blocks):
            m = re.search(r'ADR-(\d+)', b)
            if m:
                has_reeval = '重新评估条件' in b
                out.write('Block ' + str(i) + ': ADR-' + m.group(1) + ', has 重新评估条件: ' + str('重新评估条件' in b) + '\n')
                if '重新评估条件' not in b:
                    out.write('  First 200 chars: ' + repr(b[:200]) + '\n')
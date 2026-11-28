with open('plan/04-DECISIONS-PYTHON.md', 'r', encoding='utf-8') as f:
    d = f.read()

# Check ADR-020
start = d.find('## ADR-020')
end = d.find('## 待确认清单')
section = d[start:end] if start > 0 and end > 0 else ''

with open('adr20_check.txt', 'w', encoding='utf-8') as out:
    out.write('Length: ' + str(len(section)) + '\n')
    out.write('First 300 chars:\n')
    out.write(section[:300] + '\n')
    out.write('\nHas PROPOSED in first 100: ' + str('PROPOSED' in section[:100]) + '\n')
    out.write('Has PROPOSED anywhere: ' + str('PROPOSED' in section) + '\n')
    out.write('First 300 chars:\n')
    out.write(section[:300] + '\n')
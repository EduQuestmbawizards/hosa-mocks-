import json

with open('data/st-practice-pack-35q.json', encoding='utf-8') as f:
    st_data = json.load(f)

print('=== VERIFYING ST PRACTICE PACK ===')
print('Title:', st_data['test_meta']['title'])
print('Total questions:', len(st_data['questions']))

letters = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
for q in st_data['questions']:
    ans_idx = q['correct'][0]
    letter = letters[ans_idx]
    opt_text = q['options'][ans_idx] if q['options'] else 'NO OPTIONS'
    print(f"Q{q['sort_order']:02d} ({q['section'][:25]}): Ans={letter} ({opt_text[:40]}...) | Expl: {q['explanation'][:45]}...")

print('\n=== VERIFYING HCIE PRACTICE PACK ===')
with open('data/hcie-practice-pack-30q.json', encoding='utf-8') as f:
    hcie_data = json.load(f)

print('Title:', hcie_data['test_meta']['title'])
print('Total questions:', len(hcie_data['questions']))
for q in hcie_data['questions']:
    if q['type'] == 'essay':
        print(f"Q{q['sort_order']:02d} [ESSAY]: {q['stem'][:70]}...")
    else:
        ans_idx = q['correct'][0]
        letter = letters[ans_idx]
        opt_text = q['options'][ans_idx] if q['options'] else 'NO OPTIONS'
        print(f"Q{q['sort_order']:02d} ({q['section'][:25]}): Ans={letter} ({opt_text[:40]}...) | Expl: {q['explanation'][:45]}...")

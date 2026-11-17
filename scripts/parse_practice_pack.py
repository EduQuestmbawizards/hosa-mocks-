import zipfile
import xml.etree.ElementTree as ET
import json
import re

docx_path = r'data\practice_pack.docx'
with zipfile.ZipFile(docx_path) as z:
    xml_content = z.read('word/document.xml')
    tree = ET.fromstring(xml_content)

namespaces = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
body = tree.find('.//w:body', namespaces)

elements = []
for child in body:
    tag = child.tag.split('}')[-1]
    if tag == 'p':
        texts = [t.text for t in child.iterfind('.//w:t', namespaces) if t.text]
        if texts:
            elements.append(('p', ''.join(texts)))
    elif tag == 'tbl':
        rows = []
        for tr in child.findall('.//w:tr', namespaces):
            cells = []
            for tc in tr.findall('.//w:tc', namespaces):
                t_texts = [t.text for t in tc.iterfind('.//w:t', namespaces) if t.text]
                cells.append(''.join(t_texts))
            rows.append(cells)
        elements.append(('tbl', rows))

# -------------------------------------------------------------
# 1. PARSE ANSWER KEYS
# -------------------------------------------------------------
# Table 14 is elements[245]
st_key_map = {}
for row in elements[245][1]:
    for cell in row:
        cell = cell.strip()
        if not cell or cell == '—':
            continue
        m = re.match(r'^(\d+)\.\s*(.*)', cell)
        if m:
            q_num = int(m.group(1))
            val = m.group(2).strip()
            m_letter = re.match(r'^([A-H])\s*\((.*)\)$', val)
            if m_letter:
                st_key_map[q_num] = {
                    'answer': m_letter.group(1),
                    'explanation': m_letter.group(2).strip()
                }
            else:
                st_key_map[q_num] = {
                    'answer': val,
                    'explanation': f'Official standard: {val}'
                }

# Table 15 is elements[247]
hcie_key_map = {}
for row in elements[247][1]:
    for cell in row:
        cell = cell.strip()
        if not cell or cell == '—':
            continue
        m = re.match(r'^(\d+)\.\s*(.*)', cell)
        if m:
            q_num = int(m.group(1))
            val = m.group(2).strip()
            m_letter = re.match(r'^([A-H]|True|False)\s*\((.*)\)$', val)
            if m_letter:
                hcie_key_map[q_num] = {
                    'answer': m_letter.group(1),
                    'explanation': m_letter.group(2).strip()
                }
            else:
                hcie_key_map[q_num] = {
                    'answer': val,
                    'explanation': f'Official source finding: {val}'
                }

# -------------------------------------------------------------
# 2. PARSE PART 1: SURGICAL TECHNOLOGIST (Q1 - Q35)
# -------------------------------------------------------------
st_questions = []

# Pattern 1A: elements 5 to 79
# Pattern 1B: elements 81 to 115
# We can iterate through paragraphs looking for 'X. [Section] ...'
current_q = None
for idx in range(4, 116):
    el_type, text = elements[idx]
    if el_type != 'p':
        continue
    
    # Question start: e.g. '1. [Profession of CST] ...' or '16. [Case Vignette] ...'
    m_q = re.match(r'^(\d+)\.\s*(\[.*?\])?\s*(.*)', text)
    if m_q and int(m_q.group(1)) in range(1, 23):
        if current_q:
            st_questions.append(current_q)
        q_num = int(m_q.group(1))
        tag = (m_q.group(2) or '').strip('[] ')
        stem_body = m_q.group(3).strip()
        current_q = {
            'num': q_num,
            'tag': tag or 'General',
            'stem': stem_body,
            'options': [],
        }
    elif current_q and re.match(r'^[A-D]\.\s*(.*)', text):
        m_opt = re.match(r'^[A-D]\.\s*(.*)', text)
        current_q['options'].append(m_opt.group(1).strip())
if current_q:
    st_questions.append(current_q)

# Pattern 1C: Instrument Matching (Table 6, elements[118])
# Left side items: Q23 to Q30
# Right side options: A to H
tbl_instruments = elements[118][1]
# Rows 1 to 8 (skip header row 0)
right_options_st = []
for r in tbl_instruments[1:]:
    right_cell = r[1].strip()
    m_r = re.match(r'^[A-H]\.\s*(.*)', right_cell)
    if m_r:
        right_options_st.append(m_r.group(1).strip())
    else:
        right_options_st.append(right_cell)

for r in tbl_instruments[1:]:
    left_cell = r[0].strip()
    m_l = re.match(r'^(\d+)\.\s*(.*)', left_cell)
    if m_l:
        q_num = int(m_l.group(1))
        item_name = m_l.group(2).strip()
        st_questions.append({
            'num': q_num,
            'tag': 'Instrumentation, Equipment & Supplies',
            'stem': f'[Instrument & Sterilization Matching Drill] Match the exact clinical function or specification for: "{item_name}"',
            'options': list(right_options_st),
        })

# Pattern 1D: Rapid Recall Fill-in-the-Blank (Q31 to Q35) (elements 120 to 124)
drill_distractors = {
    31: [
        'Fingernails and subungual spaces under running water',
        'Palms and dorsal surfaces of both hands',
        'Forearms systematically up to 2 inches above the elbows',
        'Wrists and interdigital webs'
    ],
    32: [
        '20 total air exchanges per hour (with at least 4 outside air)',
        '12 total air exchanges per hour (with 2 outside air)',
        '15 total air exchanges per hour (with 3 outside air)',
        '25 total air exchanges per hour (with 6 outside air)'
    ],
    33: [
        'Body cavity or deep wound layer closure',
        'Subcutaneous tissue approximation closure',
        'Subcuticular skin stitch placement',
        'Surgical dressing and drape removal'
    ],
    34: [
        'Universal Protocol / Surgical Time-Out',
        'Pre-induction surgical sign-in briefing',
        'Sign-out debriefing prior to PACU transfer',
        'Postoperative anesthesia handoff review'
    ],
    35: [
        'Trendelenburg position (head-down tilt)',
        'Reverse Trendelenburg position (head-up tilt)',
        'Fowler semi-sitting position',
        'Kraske (jackknife) prone position'
    ]
}

for idx in range(119, 125):
    el_type, text = elements[idx]
    if el_type == 'p':
        m_q = re.match(r'^(\d+)\.\s*(.*)', text)
        if m_q and int(m_q.group(1)) in range(31, 36):
            q_num = int(m_q.group(1))
            st_questions.append({
                'num': q_num,
                'tag': 'OR Environment & Safety Standards',
                'stem': m_q.group(2).strip(),
                'options': drill_distractors[q_num]
            })

# Format ST questions for database
letter_to_idx = {'A': 0, 'B': 1, 'C': 2, 'D': 3, 'E': 4, 'F': 5, 'G': 6, 'H': 7}
formatted_st_questions = []

for q in sorted(st_questions, key=lambda x: x['num']):
    num = q['num']
    k_info = st_key_map.get(num, {'answer': 'A', 'explanation': ''})
    ans_key = k_info['answer']
    
    # Calculate correct index
    if ans_key in letter_to_idx:
        corr_idx = letter_to_idx[ans_key]
    else:
        # For Q31-Q35, option 0 is the exact correct answer from the key
        corr_idx = 0
        
    formatted_st_questions.append({
        'sort_order': num,
        'section': q['tag'],
        'type': 'mcq_single',
        'stem': q['stem'],
        'options': q['options'],
        'correct': [corr_idx],
        'explanation': k_info['explanation'],
        'source_ref': 'AST Core Curriculum 6th Ed. & 2026-2027 Guidelines',
        'topic': q['tag'],
        'difficulty': 'hard' if num in range(16, 23) else 'medium'
    })

print(f'Total ST questions formatted: {len(formatted_st_questions)}')

# -------------------------------------------------------------
# 3. PARSE PART 2: HEALTHCARE ISSUES EXAM (HCIE) (Q1 - Q30)
# -------------------------------------------------------------
hcie_questions = []

# Pattern 2A: elements 128 to 207
# Pattern 2B: elements 209 to 228
current_hcie_q = None
for idx in range(127, 229):
    el_type, text = elements[idx]
    if el_type != 'p':
        continue
    m_q = re.match(r'^(\d+)\.\s*(\[.*?\])?\s*(.*)', text)
    if m_q and int(m_q.group(1)) in range(1, 21):
        if current_hcie_q:
            hcie_questions.append(current_hcie_q)
        q_num = int(m_q.group(1))
        tag = (m_q.group(2) or '').strip('[] ')
        stem_body = m_q.group(3).strip()
        current_hcie_q = {
            'num': q_num,
            'tag': tag or 'Health News Recall',
            'stem': stem_body,
            'options': [],
        }
    elif current_hcie_q and re.match(r'^[A-D]\.\s*(.*)', text):
        m_opt = re.match(r'^[A-D]\.\s*(.*)', text)
        current_hcie_q['options'].append(m_opt.group(1).strip())
if current_hcie_q:
    hcie_questions.append(current_hcie_q)

# Pattern 2C: Source Matching Matrix (Table 11, elements[231])
# Left side items: Q21 to Q26
# Right side options: A to F
tbl_hcie = elements[231][1]
right_options_hcie = []
for r in tbl_hcie[1:]:
    right_cell = r[1].strip()
    m_r = re.match(r'^[A-F]\.\s*(.*)', right_cell)
    if m_r:
        right_options_hcie.append(m_r.group(1).strip())
    else:
        right_options_hcie.append(right_cell)

for r in tbl_hcie[1:]:
    left_cell = r[0].strip()
    m_l = re.match(r'^(\d+)\.\s*(.*)', left_cell)
    if m_l:
        q_num = int(m_l.group(1))
        item_text = m_l.group(2).strip()
        hcie_questions.append({
            'num': q_num,
            'tag': 'Source-to-Discovery Matching',
            'stem': f'[Source-to-Discovery Matching] Match the 2026 health research finding: "{item_text}"',
            'options': list(right_options_hcie),
        })

# Pattern 2D: Fact-Check True / False Drills (Q27 to Q30) (elements 233 to 236)
for idx in range(232, 237):
    el_type, text = elements[idx]
    if el_type == 'p':
        m_q = re.match(r'^(\d+)\.\s*(\[.*?\])?\s*(.*)', text)
        if m_q and int(m_q.group(1)) in range(27, 31):
            q_num = int(m_q.group(1))
            hcie_questions.append({
                'num': q_num,
                'tag': 'Fact-Check Verification',
                'stem': m_q.group(3).strip(),
                'options': ['True', 'False']
            })

# Pattern 2E: Tiebreaker Essay Prompt (Q31)
essay_prompt_text = elements[238][1] # Paragraph after Pattern 2E
model_scoring = elements[239][1]
hcie_questions.append({
    'num': 31,
    'tag': 'Tiebreaker Essay',
    'stem': f'{essay_prompt_text}\n\nWrite your official ~500-word analysis in the essay box below.',
    'options': [],
    'is_essay': True,
    'scoring_guide': model_scoring
})

formatted_hcie_questions = []
for q in sorted(hcie_questions, key=lambda x: x['num']):
    num = q['num']
    if q.get('is_essay'):
        formatted_hcie_questions.append({
            'sort_order': num,
            'section': 'Tiebreaker Essay',
            'type': 'essay',
            'stem': q['stem'],
            'options': [],
            'correct': [0],
            'explanation': q['scoring_guide'],
            'source_ref': 'HOSA Official Tiebreaker Essay Standard',
            'topic': 'Tiebreaker Essay',
            'difficulty': 'hard'
        })
        continue

    k_info = hcie_key_map.get(num, {'answer': 'A', 'explanation': ''})
    ans_key = k_info['answer']
    
    if ans_key == 'True':
        corr_idx = 0
    elif ans_key == 'False':
        corr_idx = 1
    elif ans_key in letter_to_idx:
        corr_idx = letter_to_idx[ans_key]
    else:
        corr_idx = 0

    formatted_hcie_questions.append({
        'sort_order': num,
        'section': q['tag'],
        'type': 'mcq_single',
        'stem': q['stem'],
        'options': q['options'],
        'correct': [corr_idx],
        'explanation': k_info['explanation'],
        'source_ref': 'Healthline, Medical News Today, Johns Hopkins & ScienceDaily (July–Nov 2026)',
        'topic': q['tag'],
        'difficulty': 'hard' if num in range(17, 21) else 'medium'
    })

print(f'Total HCIE questions formatted: {len(formatted_hcie_questions)}')

def reduce_to_4(q):
    if len(q['options']) <= 4:
        return q
    correct_idx = q['correct'][0]
    wrong_indices = [i for i in range(len(q['options'])) if i != correct_idx]
    step = max(1, len(wrong_indices) // 3)
    picked_wrong = [
        wrong_indices[0],
        wrong_indices[min(step, len(wrong_indices) - 2)],
        wrong_indices[min(step * 2, len(wrong_indices) - 1)]
    ]
    unique_wrong = list(dict.fromkeys(picked_wrong))
    for w in wrong_indices:
        if len(unique_wrong) == 3:
            break
        if w not in unique_wrong:
            unique_wrong.append(w)
    kept_indices = sorted(unique_wrong + [correct_idx])
    new_options = [q['options'][i] for i in kept_indices]
    new_correct = [kept_indices.index(correct_idx)]
    q['options'] = new_options
    q['correct'] = new_correct
    return q

formatted_st_questions = [reduce_to_4(q) for q in formatted_st_questions]
formatted_hcie_questions = [reduce_to_4(q) for q in formatted_hcie_questions]

# -------------------------------------------------------------
# 4. SAVE JSON FILES
# -------------------------------------------------------------
st_json_data = {
    'test_slug': 'st-practice-pack-2026',
    'test_meta': {
        'title': 'ST – Multi-Pattern Comprehensive Practice Pack (2026–2027)',
        'event': 'ST',
        'kind': 'practice',
        'total_questions': len(formatted_st_questions),
        'duration_min': 45,
        'sort_order': 15,
        'instant_feedback': True,
        'is_free': False,
        'shuffle_questions': False,
        'instructions': 'Official 2026–2027 HOSA Multi-Pattern Preparation Pack covering Standard MCQs, Clinical Case Vignettes, Instrument Matching, and Procedural Drills with instant feedback.'
    },
    'questions': formatted_st_questions
}

hcie_json_data = {
    'test_slug': 'hcie-practice-pack-2026',
    'test_meta': {
        'title': 'HCIE – 2026–2027 Multi-Pattern News Recall & Tiebreaker Simulation',
        'event': 'HCIE',
        'kind': 'mock',
        'total_questions': len(formatted_hcie_questions),
        'duration_min': 60,
        'sort_order': 20,
        'instant_feedback': False,
        'is_free': False,
        'shuffle_questions': False,
        'instructions': 'Full 60-minute HOSA Healthcare Issues Exam covering July 1 – November 15, 2026 health news from MNT, JHU, ScienceDaily & Healthline, plus official Tiebreaker Essay simulation.'
    },
    'questions': formatted_hcie_questions
}

with open('data/st-practice-pack-35q.json', 'w', encoding='utf-8') as f:
    json.dump(st_json_data, f, indent=2, ensure_ascii=False)

with open('data/hcie-practice-pack-30q.json', 'w', encoding='utf-8') as f:
    json.dump(hcie_json_data, f, indent=2, ensure_ascii=False)

print('Saved data/st-practice-pack-35q.json and data/hcie-practice-pack-30q.json successfully!')

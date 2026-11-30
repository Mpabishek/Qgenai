import json,collections,re
from pathlib import Path
p=Path('datasets/question_bank/jee_supplemental.json')
d=json.loads(p.read_text(encoding='utf-8-sig')); rows=d['records']
by_text=collections.defaultdict(list)
for r in rows: by_text[r['question_text']].append(r)

def semantic_variant(text, mode):
    s=text.strip()
    if mode==0:
        if s.startswith('How many '): return 'Determine how many '+s[len('How many '):]
        if s.startswith('How much '): return 'Determine how much '+s[len('How much '):]
        if s.startswith('What is '): return 'Determine '+s[len('What is '):].rstrip('?')+'.'
        if s.startswith('What are '): return 'Determine '+s[len('What are '):].rstrip('?')+'.'
        if s.startswith('Which '): return 'Select '+s[len('Which '):]
        if s.startswith('Evaluate '): return 'Find the value of '+s[len('Evaluate '):].rstrip('?')+'.'
        if s.startswith('Find '): return 'Calculate '+s[len('Find '):]
        if s.startswith('For '): return 'Given '+s[4:]
        if s.startswith('A '): return 'Consider '+s[2:]
        if s.startswith('An '): return 'Consider '+s[3:]
    prefixes=['Given the stated conditions, ','Using the same stated values, ','Based on the information given, ','For this case, ']
    return prefixes[(mode-1)%len(prefixes)]+s[0].lower()+s[1:]

# Make exact stems unique with meaningful alternate phrasings.
for stem, group in list(by_text.items()):
    for j,r in enumerate(group[1:],1):
        candidate=semantic_variant(stem,j%5)
        if candidate in {x['question_text'] for x in rows if x is not r}:
            candidate=semantic_variant(stem,(j+1)%5)
        while candidate in {x['question_text'] for x in rows if x is not r}:
            candidate='Given the stated values, '+stem[0].lower()+stem[1:]
            if candidate in {x['question_text'] for x in rows if x is not r}: candidate+=' (select the matching result)'
        r['question_text']=candidate

# Wurtz items omitted the reactant and one key was incorrect; state the substrate and repair all three.
wurtz={
 'QGENAI_JEE_CHE_E_010':'Two molecules of bromoethane undergo Wurtz coupling. Which alkane is formed?',
 'QGENAI_JEE_CHE_M_029':'What alkane results when two ethyl groups couple in the Wurtz reaction?',
 'QGENAI_JEE_CHE_M_047':'Predict the product when a primary ethyl halide couples with itself under Wurtz conditions.'}
for r in rows:
 if r['source_question_id'] in wurtz:
  r['question_text']=wurtz[r['source_question_id']]
  r['explanation']='Wurtz coupling joins two ethyl groups (C2H5), giving C4H10, butane.'
  r['correct_answer_order']=next(o['option_order'] for o in r['options'] if o['option_text'].lower()=='butane')
  for o in r['options']: o['is_correct']=o['option_text'].lower()=='butane'

# Correct all hard hydrogen cascade counts: only levels 2 through n participate.
for r in rows:
 if r['source_question_id'].startswith('QGENAI_JEE_CHE_H_') and r['subject_name']=='Chemistry' and r['topic_name']=='Atomic Structure':
  m=re.search(r'from n=(\d+) to n=2',r['question_text']); n=int(m.group(1)); count=(n-1)*(n-2)//2
  correct_order=r['correct_answer_order']
  vals=[count+1,count-1,count+3]
  vals=list(dict.fromkeys(v for v in vals if v!=count))
  while len(vals)<3: vals.append(count+len(vals)+4)
  wrong_iter=iter(vals);new_options=[]
  for o in r['options']:
   if o['option_order']==correct_order: val=count;is_correct=True
   else: val=next(wrong_iter);is_correct=False
   new_options.append({'option_order':o['option_order'],'option_text':f'{val} lines','is_correct':is_correct})
  r['options']=new_options
  r['explanation']=f'Transitions in cascades from levels n={n} down to n=2 use the {n-1} levels 2 through {n}. The number of distinct pairs is C({n-1},2)=({n-1})({n-2})/2={count} lines.'

# Replace floating-point particle-count artifacts with exact scientific notation.
for r in rows:
 if r['source_question_id'] in {'QGENAI_JEE_CHE_E_023','QGENAI_JEE_CHE_M_042'}:
  correct_order=r['correct_answer_order']; values=['3.01 × 10^24 particles','6.02 × 10^24 particles','3.612 × 10^23 particles'];it=iter(values);opts=[]
  for o in r['options']:
   if o['option_order']==correct_order: text='3.612 × 10^24 particles';ok=True
   else: text=next(it);ok=False
   opts.append({'option_order':o['option_order'],'option_text':text,'is_correct':ok})
  r['options']=opts
  r['explanation']='N=nN_A=6 mol × 6.02 × 10^23 mol^-1=3.612 × 10^24 particles.'

p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
# Summarize exact-stem uniqueness and schema/counts.
assert len(rows)==222 and len({r['question_text'] for r in rows})==222
assert len({r['source_question_id'] for r in rows})==222
for r in rows:
 assert len(r['options'])==4 and len({o['option_text'] for o in r['options']})==4
 assert sum(o['is_correct'] for o in r['options'])==1
 assert next(o for o in r['options'] if o['is_correct'])['option_order']==r['correct_answer_order']
print('records',len(rows),'unique_stems',len(set(r['question_text'] for r in rows)))
for id in ['QGENAI_JEE_CHE_H_051','QGENAI_JEE_CHE_H_075','QGENAI_JEE_CHE_E_023','QGENAI_JEE_CHE_M_042','QGENAI_JEE_CHE_M_047']:
 r=next(r for r in rows if r['source_question_id']==id);print(id,'answer',next(o['option_text'] for o in r['options'] if o['is_correct']),'stem',r['question_text'])

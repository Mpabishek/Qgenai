import json
from pathlib import Path
p=Path('datasets/question_bank/jee_supplemental.json'); d=json.loads(p.read_text(encoding='utf-8-sig'))
by={r['source_question_id']:r for r in d['records']}
def replace_item(id,stem,correct,wrongs,explanation):
 r=by[id]; pos=r['correct_answer_order']; vals=list(wrongs); opts=[]
 for order in range(1,5):
  if order==pos: txt=correct;ok=True
  else: txt=vals.pop(0);ok=False
  opts.append({'option_order':order,'option_text':txt,'is_correct':ok})
 r['question_text']=stem;r['options']=opts;r['correct_answer_order']=pos;r['explanation']=explanation
# Keep one cascade question; move its duplicate to a distinct atomic-structure skill.
replace_item('QGENAI_JEE_CHE_H_075','How many radial nodes does a 4p orbital have?','2',['1','0','3'],'The number of radial nodes is n−l−1. For a 4p orbital, n=4 and l=1, so it has 4−1−1=2 radial nodes.')
# Keep one particle-count item; use dilution in the parallel Medium item.
replace_item('QGENAI_JEE_CHE_M_042','What volume of 2.0 M stock solution is needed to prepare 250 mL of a 0.40 M solution?','50 mL',['25 mL','40 mL','100 mL'],'Use C₁V₁=C₂V₂. Thus V₁=(0.40×250 mL)/(2.0)=50 mL.')
# Retain a single Wurtz-coupling item and use distinct Organic Chemistry concepts for Easy and Medium.
replace_item('QGENAI_JEE_CHE_E_010','Which functional group characterizes ethanoic acid (CH₃COOH)?','Carboxylic acid',['Alcohol','Aldehyde','Ketone'],'Ethanoic acid contains the −COOH carboxyl group.')
replace_item('QGENAI_JEE_CHE_M_029','What is the major product when HBr adds to propene in the absence of peroxides?','2-bromopropane',['1-bromopropane','1,2-dibromopropane','propan-2-ol'],'Without peroxides, electrophilic addition follows Markovnikov orientation: H adds to the terminal carbon and Br to the more substituted carbon, forming 2-bromopropane.')
# Review the specifically cited paired concepts and preserve question-bank invariants.
assert len(d['records'])==222 and len({r['question_text'] for r in d['records']})==222
assert len({r['source_question_id'] for r in d['records']})==222
for r in d['records']:
 assert len(r['options'])==4 and len({o['option_text'] for o in r['options']})==4
 assert sum(o['is_correct'] for o in r['options'])==1
 assert next(o for o in r['options'] if o['is_correct'])['option_order']==r['correct_answer_order']
p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
for id in ['QGENAI_JEE_CHE_H_051','QGENAI_JEE_CHE_H_075','QGENAI_JEE_CHE_E_023','QGENAI_JEE_CHE_M_042','QGENAI_JEE_CHE_E_010','QGENAI_JEE_CHE_M_029','QGENAI_JEE_CHE_M_047']:
 r=by[id]; print(id,r['topic_name'],r['question_text'].encode('unicode_escape').decode(),next(o['option_text'] for o in r['options'] if o['is_correct']))
print('records',len(d['records']),'unique stems',len({r['question_text'] for r in d['records']}))

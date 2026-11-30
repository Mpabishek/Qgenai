import json
from pathlib import Path
p=Path('datasets/question_bank/jee_supplemental.json');d=json.loads(p.read_text(encoding='utf-8-sig'));by={r['source_question_id']:r for r in d['records']}
def set_item(i,stem,correct,wrong,why):
 r=by[i]; pos=r['correct_answer_order']; wrong=list(wrong);opts=[]
 for n in range(1,5):
  if n==pos: t=correct;ok=True
  else: t=wrong.pop(0);ok=False
  opts.append({'option_order':n,'option_text':t,'is_correct':ok})
 r.update(question_text=stem,options=opts,correct_answer_order=pos,explanation=why)
# Distinct hard equilibrium skills: equilibrium composition, Kp/Kc, common-ion solubility.
set_item('QGENAI_JEE_CHE_H_059','For A(g)+B(g)⇌2C(g), initially [A]=[B]=1.0 M and [C]=0. At equilibrium [C]=0.80 M. Find Kc.','1.78',['0.80','0.44','2.78'],'Forming 0.80 M C consumes 0.40 M each of A and B. Thus [A]=[B]=0.60 M and Kc=[C]²/([A][B])=0.80²/(0.60²)=1.78.')
set_item('QGENAI_JEE_CHE_H_065','For 2SO₂(g)+O₂(g)⇌2SO₃(g), which relation connects Kp and Kc?','Kp=Kc/(RT)',['Kp=Kc(RT)','Kp=Kc(RT)²','Kp=Kc'],'Δn_gas=2−3=−1; therefore Kp=Kc(RT)^Δn=Kc/(RT).')
set_item('QGENAI_JEE_CHE_H_071','AgCl(s)⇌Ag⁺+Cl⁻ has Ksp=1.0×10⁻¹⁰. Estimate its molar solubility in 0.10 M NaCl.','1.0×10⁻⁹ M',['1.0×10⁻⁵ M','1.0×10⁻¹⁰ M','1.0×10⁻⁹ M as the solubility in pure water'],'With [Cl⁻]≈0.10 M from NaCl, Ksp=s(0.10+s)≈0.10s, so s≈1.0×10⁻¹⁰/0.10=1.0×10⁻⁹ M.')
# Distinct hard kinematics skills: relative velocity, projectile from a height, average speed.
set_item('QGENAI_JEE_PHY_H_206','A cyclist moves horizontally at 10 m s⁻¹ while rain falls vertically at 10 m s⁻¹. What is the rain speed relative to the cyclist?','10√2 m s⁻¹',['10 m s⁻¹','20 m s⁻¹','5√2 m s⁻¹'],'The relative-velocity components are 10 m s⁻¹ horizontally and 10 m s⁻¹ vertically, so the magnitude is √(10²+10²)=10√2 m s⁻¹.')
set_item('QGENAI_JEE_PHY_H_212','A projectile is fired upward from a 20 m cliff with vertical speed 10 m s⁻¹. Using g=10 m s⁻², how long until it reaches the ground?','(1+√5) s',['2 s','3 s','4 s'],'Set vertical displacement from ground to zero: 20+10t−5t²=0. The positive root is t=(10+√500)/10=1+√5 s.')
set_item('QGENAI_JEE_PHY_H_218','A vehicle covers the first half of a route at 30 m s⁻¹ and the second half at 60 m s⁻¹. Find its average speed over the route.','40 m s⁻¹',['45 m s⁻¹','30 m s⁻¹','50 m s⁻¹'],'For equal distances, average speed is the harmonic mean: 2v₁v₂/(v₁+v₂)=2·30·60/90=40 m s⁻¹.')
# Validate file invariants and confirm the duplicate clusters are gone.
rows=d['records'];assert len(rows)==222 and len({r['source_question_id'] for r in rows})==222 and len({r['question_text'] for r in rows})==222
for r in rows:
 assert len(r['options'])==4 and len({o['option_text'] for o in r['options']})==4 and sum(o['is_correct'] for o in r['options'])==1
 assert next(o['option_order'] for o in r['options'] if o['is_correct'])==r['correct_answer_order']
p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
for i in ['QGENAI_JEE_CHE_H_053','QGENAI_JEE_CHE_H_059','QGENAI_JEE_CHE_H_065','QGENAI_JEE_CHE_H_071','QGENAI_JEE_PHY_H_200','QGENAI_JEE_PHY_H_206','QGENAI_JEE_PHY_H_212','QGENAI_JEE_PHY_H_218']:
 r=by[i];print(i,r['topic_name'],r['question_text'],next(o['option_text'] for o in r['options'] if o['is_correct']))
print('records',len(rows),'unique stems',len({r['question_text'] for r in rows}))

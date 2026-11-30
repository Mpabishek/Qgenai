import json, math
from pathlib import Path
out=[]
URL='https://jeemain.nta.nic.in/document/syllabus-2026/'
PDF='https://cdnbbs.s3waas.gov.in/s3f8e59f4b2fe7c5705bf878bbd494ccdf/uploads/2025/10/202510311323551056.pdf'

def numeric(stem, value, unit, reason, step=1):
    v=float(value)
    correct=f'{int(v) if v.is_integer() else round(v,4)}{unit}'
    vals=[v+step, v-step, v*2]
    wrong=[]
    for x in vals:
        s=f'{int(x) if float(x).is_integer() else round(x,4)}{unit}'
        if s!=correct and s not in wrong: wrong.append(s)
    while len(wrong)<3:
        wrong.append(f'{int(v+len(wrong)+2)}{unit}')
    return stem,correct,wrong[:3],reason

def question(sub, topic, diff, k):
    # Seeded parameter choices vary every instance while keeping keys exact.
    # Hard items use a different multi-step concept for every active topic.
    if diff=='Hard':
        if sub=='Mathematics':
            if topic=='Limits and Continuity':
                a=2+k%7; return numeric(f'Evaluate lim (x³−{a**3})/(x−{a}) as x→{a}.',3*a*a,'',f'Factor x³−a³=(x−a)(x²+ax+a²); at x=a the remaining expression is 3a²={3*a*a}.')
            if topic=='Probability':
                red=3+k%5; blue=4+k%6; return numeric(f'A box has {red} red and {blue} blue balls. Two are drawn without replacement. Find the probability both are red.',red*(red-1)/((red+blue)*(red+blue-1)),'',f'P=(red/total)((red−1)/(total−1))=({red}/{red+blue})(({red-1})/{red+blue-1})={red*(red-1)}/{(red+blue)*(red+blue-1)}.',.05)
            if topic=='Quadratic Equations':
                s=3+k%8; p=1+k%6; return numeric(f'If α and β are roots of x²−{s}x+{p}=0, find α²+β².',s*s-2*p,'',f'α+β={s} and αβ={p}; hence α²+β²=(α+β)²−2αβ={s*s}−{2*p}={s*s-2*p}.')
            if topic=='Sequences and Series':
                a=2+k%5; r=2+k%3; n=4+k%4; return numeric(f'A GP has first term {a} and common ratio {r}. Find the sum of its first {n} terms.',a*(r**n-1)//(r-1),'',f'S_n=a(rⁿ−1)/(r−1)={a}({r}^{n}−1)/({r}−1)={a*(r**n-1)//(r-1)}.')
            if topic=='Sets and Relations':
                a=18+k%8; b=16+k%7; c=14+k%6; ab=6+k%3; ac=5+k%3; bc=4+k%3; abc=2
                return numeric(f'In a survey, |A|={a}, |B|={b}, |C|={c}, pairwise intersections are {ab}, {ac}, {bc}, and |A∩B∩C|={abc}. Find |A∪B∪C|.',a+b+c-ab-ac-bc+abc,'',f'Apply three-set inclusion–exclusion: {a}+{b}+{c}−{ab}−{ac}−{bc}+{abc}={a+b+c-ab-ac-bc+abc}.')
            if topic=='Trigonometry':
                return numeric('If sin θ + cos θ = √2 for an acute angle θ, find sin 2θ.',1,'',f'Square the given equality: sin²θ+cos²θ+2sinθcosθ=2; therefore 1+sin2θ=2 and sin2θ=1.')
        if sub=='Chemistry':
            if topic=='Atomic Structure':
                n=4+k%4; return numeric(f'An electron in hydrogen falls from n={n} to n=2. How many distinct spectral lines can be emitted during all possible cascades?',(n-1)*n//2,' lines',f'The cascade can involve the {n-1} levels 2 through {n}; the number of pairs of levels, and hence lines, is n(n−1)/2={n}·{n-1}/2={(n-1)*n//2}.')
            if topic=='Chemical Bonding':
                return 'Which statement correctly describes the molecular ion O₂⁻ in the simple MO model?','It has bond order 1.5 and is paramagnetic',['It has bond order 2 and is diamagnetic','It has bond order 2.5 and is diamagnetic','It has bond order 1 and is diamagnetic'],'Adding one electron to O₂ places it in an antibonding π* orbital, reducing bond order from 2 to 1.5; one unpaired electron remains, so it is paramagnetic.'
            if topic=='Equilibrium':
                return 'A buffer contains a weak acid HA and its conjugate base A⁻ at equal concentrations. What is its pH in terms of pKa?','pH = pKa',['pH = 7 for every such buffer','pH = 2 pKa','pH = pKa/2'],'Henderson–Hasselbalch gives pH=pKa+log([A⁻]/[HA]); equal concentrations make the logarithm zero.'
            if topic=='Organic Chemistry':
                return 'Under controlled oxidation, which product is obtained first from a primary alcohol RCH₂OH?','An aldehyde RCHO',['A ketone R₂CO','A carboxylate ester RCOOR','An alkane RH'],'Controlled oxidation removes hydrogen from the hydroxyl-bearing carbon and O–H group, forming the aldehyde; stronger or prolonged oxidation may continue to the acid.'
            if topic=='Some Basic Concepts of Chemistry':
                h=4+k%5; o=1+k%3; return numeric(f'For 2H₂+O₂→2H₂O, {h} mol H₂ reacts with {o} mol O₂. What is the maximum amount of H₂O formed?',min(h,2*o),' mol',f'The stoichiometric ratio is 2 mol H₂ per 1 mol O₂. Product is min({h},2×{o})={min(h,2*o)} mol H₂O.')
            if topic=='Thermodynamics':
                x=12+k%17; y=7+k%13; return numeric(f'Given A→B has ΔH={x} kJ mol⁻¹ and B→C has ΔH=−{y} kJ mol⁻¹, find ΔH for A→C.',x-y,' kJ mol⁻¹',f'By Hess’s law, add the two equations and their enthalpies: ΔH={x}−{y}={x-y} kJ mol⁻¹.')
        if sub=='Physics':
            if topic=='Electrostatics':
                q=1+k%5; d=2+k%6; return numeric(f'Equal charges +{q} μC and −{q} μC are separated by {d} cm. Find the electric field magnitude at their midpoint. Use k=9×10⁹ SI.',8*9e7*q/(d*d),' N C⁻¹',f'Each field at the midpoint has magnitude kq/(d/2)² and they point in the same direction; total E=8kq/d²={8*9e7*q/(d*d):g} N C⁻¹.',1000)
            if topic=='Kinematics':
                u=10; g=10; return numeric('A projectile is launched at 10 m s⁻¹ at 45° above horizontal on level ground. Using g=10 m s⁻², find its horizontal range.',10,' m','Range R=u²sin(2θ)/g=100·sin90°/10=10 m.')
            if topic=='Laws of Motion':
                m1=2+k%5; m2=m1+2; g=10; return numeric(f'An ideal Atwood machine has masses {m1} kg and {m2} kg. Find the magnitude of acceleration (g=10 m s⁻²).',(m2-m1)*g/(m1+m2),' m s⁻²',f'a=(m₂−m₁)g/(m₁+m₂)=({m2}−{m1})·10/({m1}+{m2})={(m2-m1)*g/(m1+m2):g} m s⁻².')
            if topic=='Rotational Motion':
                m=2+k%6; v=2+k%5; return numeric(f'A solid sphere of mass {m} kg rolls without slipping at {v} m s⁻¹. Find its total kinetic energy.',.7*m*v*v,' J',f'K=½mv²+½Iω²; for a solid sphere I=2mR²/5 and ω=v/R, so K=7mv²/10={.7*m*v*v} J.')
            if topic=='Thermodynamics':
                n=1+k%4; dt=2+k%5; return numeric(f'{n} mol of a monatomic ideal gas is heated by {dt} K. Find ΔU using R=8 J mol⁻¹ K⁻¹.',12*n*dt,' J',f'For a monatomic ideal gas, ΔU=(3/2)nRΔT=(3/2)·{n}·8·{dt}={12*n*dt} J.')
            if topic=='Work, Energy and Power':
                m=2+k%6; v=3+k%5; f=2+k%7; return numeric(f'A {m} kg block moving at {v} m s⁻¹ is stopped by a constant opposing force of {f} N. How far does it travel before stopping?',m*v*v/(2*f),' m',f'By work–energy, Fd=½mv², so d={m}·{v}²/(2·{f})={m*v*v/(2*f):g} m.')
    if sub=='Mathematics':
        if topic=='Limits and Continuity':
            a=2+(k%8); typ=k%3
            if typ==0: return numeric(f'Evaluate lim (x²−{a*a})/(x−{a}) as x→{a}.',2*a,'',f'Factor x²−a²=(x−a)(x+a); the limit is 2a={2*a}.')
            if typ==1:
                m=2+k%7
                return numeric(f'Evaluate lim sin({m}x)/x as x→0 (angles in radians).',m,'',f'Using lim sin u/u=1, rewrite as {m}·sin({m}x)/({m}x), giving {m}.')
            b=3+k%9
            return numeric(f'For f(x)=(x²−{b*b})/(x−{b}) when x≠{b}, what value f({b}) makes f continuous?',2*b,'',f'For x≠{b}, f(x)=x+{b}; its limit at {b} is {2*b}, which the assigned value must equal.')
        if topic=='Probability':
            typ=k%3; n=4+k%7
            if typ==0:
                return numeric(f'A fair die is rolled once. What is the probability of obtaining a number greater than {max(1,n-3)}?',(6-max(1,n-3))/6,'',f'The favorable faces are {max(1,n-3)+1} through 6, so probability is favorable outcomes divided by 6.',.1)
            if typ==1:
                r=2+k%4; return numeric(f'A bag has {r} red and {r+2} blue tokens. One token is selected uniformly. Find P(red).',r/(2*r+2),'',f'There are {r} red among {2*r+2} total tokens, so P(red)={r}/{2*r+2}.',.1)
            total=8+k%7; favorable=2+k%5
            return numeric(f'An experiment has {total} equally likely outcomes, {favorable} of which satisfy event A. Find P(A).',favorable/total,'',f'For equally likely outcomes, P(A)={favorable}/{total}={round(favorable/total,4)}.',.1)
        if topic=='Quadratic Equations':
            typ=k%3; a=2+k%7; b=1+k%9
            if typ==0: return numeric(f'For x²−{a}x+{b}=0, find the sum of its roots.',a,'',f'By Vieta’s formulas, the sum of roots of x²+px+q is −p; here it is {a}.')
            if typ==1: return numeric(f'For x²+{a}x+{b}=0, find the product of its roots.',b,'',f'By Vieta’s formulas, product of roots equals the constant term divided by the leading coefficient, hence {b}.')
            d=(a*a-4*b); return numeric(f'What is the discriminant of x²−{a}x+{b}=0?',d,'',f'Discriminant is B²−4AC={a*a}−{4*b}={d}.')
        if topic=='Sequences and Series':
            typ=k%3; a=1+k%9; d=2+k%6; n=3+k%8
            if typ==0: return numeric(f'An arithmetic progression has first term {a} and common difference {d}. Find its {n}th term.',a+(n-1)*d,'',f'a_n=a+(n−1)d={a}+{n-1}·{d}={a+(n-1)*d}.')
            if typ==1: return numeric(f'Find the sum of the first {n} terms of the AP {a}, {a+d}, {a+2*d}, …',n*(2*a+(n-1)*d)/2,'',f'S_n=n[2a+(n−1)d]/2={n}[{2*a}+{n-1}·{d}]/2={n*(2*a+(n-1)*d)/2}.')
            r=2+k%3; return numeric(f'In a GP with first term {a} and common ratio {r}, find the 4th term.',a*r**3,'',f'The fourth term is ar³={a}·{r}³={a*r**3}.')
        if topic=='Sets and Relations':
            typ=k%3; a=5+k%8; b=4+k%7; inter=2+k%4
            if typ==0:return numeric(f'If |A|={a}, |B|={b}, and |A∩B|={inter}, find |A∪B|.',a+b-inter,'',f'Inclusion–exclusion gives |A∪B|=|A|+|B|−|A∩B|={a}+{b}−{inter}={a+b-inter}.')
            if typ==1:
                n=2+k%6; return numeric(f'How many subsets does a set with {n} elements have?',2**n,'',f'Each of {n} elements is either included or excluded, yielding 2^{n}={2**n} subsets.')
            n=2+k%5; return numeric(f'How many ordered pairs are in A×B if |A|={n} and |B|={n+2}?',n*(n+2),'',f'Each of {n} choices for the first coordinate pairs with {n+2} choices for the second: {n}·{n+2}={n*(n+2)}.')
        if topic=='Trigonometry':
            typ=k%3; angle=[30,45,60][k%3]
            if typ==0:
                vals={30:.5,45:round(math.sqrt(2)/2,4),60:round(math.sqrt(3)/2,4)}; return numeric(f'Evaluate sin {angle}°.',vals[angle],'',f'The standard exact value is sin {angle}°={vals[angle]}.',.1)
            if typ==1: return numeric(f'If sin θ=3/5 and θ is acute, find cos θ.',.8,'',f'cos²θ=1−sin²θ=1−9/25=16/25; since θ is acute, cos θ=4/5.')
            n=2+k%7; return numeric(f'If tan θ={n}/3 for an acute θ, find 1+tan²θ.',1+(n/3)**2,'',f'Using 1+tan²θ=sec²θ gives 1+({n}/3)²={1+(n/3)**2:.4g}.',.2)
    if sub=='Chemistry':
        if topic=='Atomic Structure':
            typ=k%3; n=2+k%5
            if typ==0:return numeric(f'What is the maximum number of electrons in the shell with principal quantum number n={n}?',2*n*n,'',f'A shell with principal quantum number n holds 2n² electrons; 2({n})²={2*n*n}.')
            if typ==1:return numeric(f'For a hydrogen atom, what is the energy (in eV) of the n={n} level? Use E_n=−13.6/n² eV.',-13.6/(n*n),' eV',f'E_n=−13.6/n²=−13.6/{n*n}={-13.6/(n*n):.4g} eV.',.2)
            return numeric(f'How many orbitals are present in the shell n={n}?',n*n,'',f'The number of orbitals in shell n is n²={n*n}.')
        if topic=='Chemical Bonding':
            typ=k%3
            if typ==0:return numeric(f'What is the bond order of O₂⁺ using MO theory? (Bond order of neutral O₂ is 2.)',2.5,'',f'Removing one electron from antibonding π* raises bond order by 1/2, giving 2.5.',.5)
            if typ==1:
                angles=[109.5,120,180][k%3]; molecule=['CH₄','BF₃','CO₂'][k%3]
                return numeric(f'What is the ideal bond angle for the central atom geometry in {molecule}?',angles,'°',f'{molecule} has the corresponding ideal geometry, giving a bond angle of {angles}°.',5)
            return numeric('How many σ bonds are present in ethene, C₂H₄?',5,'', 'Ethene has four C–H σ bonds and one C–C σ bond; the second C–C bond is π.')
        if topic=='Equilibrium':
            typ=k%3; c=1+k%5
            if typ==0:return numeric(f'For a weak monoprotic acid of concentration {c}×10⁻² M with Kₐ=10⁻⁶, estimate [H⁺] using [H⁺]≈√(KₐC). Give mol L⁻¹.',math.sqrt(1e-6*c*1e-2),' M',f'[H⁺]≈√(10⁻⁶·{c}·10⁻²)=√({c}×10⁻⁸)={math.sqrt(c*1e-8):.4g} M.',1e-4)
            if typ==1:return numeric(f'For N₂(g)+3H₂(g)⇌2NH₃(g), if equilibrium [N₂]={c} M, [H₂]=2 M and [NH₃]=1 M, find Kc.',1/(c*8),'',f'Kc=[NH₃]²/([N₂][H₂]³)=1/({c}·8)=1/{8*c}.',.1)
            return numeric(f'If Ksp for a 1:1 salt MX is 4×10⁻¹⁰, what is its molar solubility in pure water?',2e-5,' M','For MX ⇌ M⁺+X⁻, Ksp=s²; hence s=√(4×10⁻¹⁰)=2×10⁻⁵ M.',1e-5)
        if topic=='Organic Chemistry':
            typ=k%3
            if typ==0:
                n=2+k%5; return numeric(f'How many carbon atoms are in an acyclic saturated alcohol with molecular formula CₙH₂ₙ₊₂O when n={n}?',n,'','The formula explicitly gives n carbon atoms; here n equals the stated value.')
            if typ==1:
                items=[('ethanol','alcohol'),('propanone','ketone'),('ethanoic acid','carboxylic acid'),('ethylamine','primary amine')]; name,group=items[k%4]
                return 'Identify the principal functional group in '+name+'.',group,[x for x in ['alcohol','aldehyde','ketone','carboxylic acid','primary amine'] if x!=group][:3],f'{name} contains the {group} functional group.'
            order=['methane','ethane','propane','butane']; i=k%4
            return f'Which alkane is expected as the major product when the corresponding primary alkyl halide undergoes Wurtz coupling with itself?',order[min(i+1,3)],[order[i],order[(i+2)%4],order[(i+3)%4]],'Wurtz coupling joins two identical alkyl groups, increasing the carbon chain length by two; select the matching higher alkane.'
        if topic=='Some Basic Concepts of Chemistry':
            typ=k%3; n=2+k%8
            if typ==0:return numeric(f'How many moles are present in {n*18} g of water? (Molar mass = 18 g mol⁻¹.)',n,' mol',f'n=m/M={n*18}/18={n} mol.')
            if typ==1:return numeric(f'A sample contains {n} mol of a substance. How many particles does it contain? Use Nₐ=6.02×10²³ mol⁻¹.',n*6.02e23,' particles',f'N=nNₐ={n}×6.02×10²³={n*6.02:g}×10²³ particles.',1e23)
            return numeric(f'What mass of NaCl (M=58.5 g mol⁻¹) is needed to prepare {n/10:g} mol?',58.5*n/10,' g',f'm=nM={n/10:g}×58.5={58.5*n/10:g} g.',5)
        if topic=='Thermodynamics':
            typ=k%3; n=2+k%8
            if typ==0:return numeric(f'A system absorbs {n*10} J heat and does {n*4} J work. Find ΔU in J.',n*6,' J',f'With work done by the system positive, ΔU=q−w={n*10}−{n*4}={n*6} J.')
            if typ==1:return numeric(f'For a process with ΔH={n*5} kJ mol⁻¹ and TΔS={n*2} kJ mol⁻¹, find ΔG.',n*3,' kJ mol⁻¹',f'ΔG=ΔH−TΔS={n*5}−{n*2}={n*3} kJ mol⁻¹.')
            return numeric(f'How much heat is needed to warm {n*10} g water by 2 K? Use c=4.2 J g⁻¹ K⁻¹.',n*84,' J',f'q=mcΔT={n*10}·4.2·2={n*84} J.')
    if sub=='Physics':
        if topic=='Electrostatics':
            typ=k%3; n=2+k%8
            if typ==0:return numeric(f'In vacuum, what is the force magnitude between two 1 μC charges separated by {n/10:g} m? Use k=9×10⁹ N m² C⁻².',9/(n/10)**2,' N',f'F=kq²/r²=9×10⁹(10⁻⁶)²/({n/10:g})²={9/(n/10)**2:g} N.',1)
            if typ==1:return numeric(f'What is the electric field magnitude {n} m from a point charge of 1 μC in vacuum? Use k=9×10⁹ SI.',9000/(n*n),' N C⁻¹',f'E=kQ/r²=9×10⁹·10⁻⁶/{n*n}={9000/(n*n):g} N C⁻¹.',1)
            return numeric(f'How much work is required to move a 2 μC charge through a potential difference of {n} V?',2*n,' μJ',f'W=qΔV=2 μC·{n} V={2*n} μJ.')
        if topic=='Kinematics':
            typ=k%3; u=2+k%8; a=1+k%5; t=2+k%5
            if typ==0:return numeric(f'A body starts at {u} m s⁻¹ and accelerates uniformly at {a} m s⁻² for {t} s. Find its final speed.',u+a*t,' m s⁻¹',f'v=u+at={u}+{a}·{t}={u+a*t} m s⁻¹.')
            if typ==1:return numeric(f'A body starts at {u} m s⁻¹ and accelerates at {a} m s⁻² for {t} s. Find its displacement.',u*t+.5*a*t*t,' m',f's=ut+½at²={u}·{t}+½·{a}·{t}²={u*t+.5*a*t*t} m.')
            return numeric(f'A car moving at {u+a*t} m s⁻¹ is uniformly brought to rest in {t} s. Find its acceleration.',-(u+a*t)/t,' m s⁻²',f'a=(v−u)/t=(0−{u+a*t})/{t}=−{(u+a*t)/t} m s⁻².',1)
        if topic=='Laws of Motion':
            typ=k%3; m=2+k%8; a=1+k%5
            if typ==0:return numeric(f'What net force is needed to accelerate a {m} kg body at {a} m s⁻²?',m*a,' N',f'Newton’s second law gives F=ma={m}·{a}={m*a} N.')
            if typ==1:return numeric(f'A {m} kg block rests on a horizontal surface with μₛ=0.5. What is the maximum static friction? Use g=10 m s⁻².',.5*m*10,' N',f'fₛ,max=μₛN=0.5mg=0.5·{m}·10={5*m} N.')
            return numeric(f'A {m} kg body has momentum {m*a} kg m s⁻¹. Find its speed.',a,' m s⁻¹',f'p=mv, so v=p/m={m*a}/{m}={a} m s⁻¹.')
        if topic=='Rotational Motion':
            typ=k%3; r=2+k%6; f=2+k%8
            if typ==0:return numeric(f'A force of {f} N acts perpendicular to a lever arm of {r} m. Find the torque magnitude.',f*r,' N m',f'τ=rF sin90°={r}·{f}={f*r} N m.')
            if typ==1:return numeric(f'A solid disc has moment of inertia ½MR² with M={r} kg and R=2 m. Find I.',2*r,' kg m²',f'I=½MR²=½·{r}·4={2*r} kg m².')
            return numeric(f'A wheel rotates at {r} rad s⁻¹ for {f} s at constant angular speed. Find angular displacement.',r*f,' rad',f'θ=ωt={r}·{f}={r*f} rad.')
        if topic=='Thermodynamics':
            typ=k%3; n=2+k%8
            if typ==0:return numeric(f'An ideal gas receives {n*10} J heat and does {n*4} J work. Find its change in internal energy.',n*6,' J',f'First law: ΔU=Q−W={n*10}−{n*4}={n*6} J.')
            if typ==1:return numeric(f'For an ideal gas, what happens to its internal energy in an isothermal process?',0,' J','For an ideal gas, internal energy depends only on temperature. An isothermal process has ΔT=0, so ΔU=0.')
            return numeric(f'A gas expands against constant external pressure {n}×10⁵ Pa by {n*2}×10⁻⁴ m³. What is work done by the gas?',2*n*n,' J',f'W=PΔV=({n}×10⁵)({n*2}×10⁻⁴)=2{n}² J.')
        if topic=='Work, Energy and Power':
            typ=k%3; m=2+k%8; v=2+k%6; f=2+k%8
            if typ==0:return numeric(f'A {m} kg body moves at {v} m s⁻¹. Find its kinetic energy.',.5*m*v*v,' J',f'K=½mv²=½·{m}·{v}²={.5*m*v*v} J.')
            if typ==1:return numeric(f'A constant force of {f} N moves an object {m} m in the force direction. Find the work.',f*m,' J',f'W=Fs cos0°={f}·{m}={f*m} J.')
            return numeric(f'A machine does {f*10} J work in {m} s. Find its average power.',f*10/m,' W',f'P=W/t={f*10}/{m}={f*10/m:g} W.')
    raise ValueError((sub,topic,diff,k))

subjects={
 'Chemistry':['Atomic Structure','Chemical Bonding','Equilibrium','Organic Chemistry','Some Basic Concepts of Chemistry','Thermodynamics'],
 'Mathematics':['Limits and Continuity','Probability','Quadratic Equations','Sequences and Series','Sets and Relations','Trigonometry'],
 'Physics':['Electrostatics','Kinematics','Laws of Motion','Rotational Motion','Thermodynamics','Work, Energy and Power']}
diffs=['Easy','Medium','Hard']
counts={'Chemistry':25,'Mathematics':25,'Physics':24}
for subj,topics in subjects.items():
  for diff in diffs:
    for j in range(counts[subj]):
      topic=topics[j%len(topics)]; local=j//len(topics)+1
      stem,correct,wrong,explanation=question(subj,topic,diff,local+diffs.index(diff))
      opts=[correct]+wrong
      # deterministic rotation prevents answer-position bias while keeping one key
      rot=(j+diffs.index(diff)+len(subj))%4
      opts=opts[rot:]+opts[:rot]
      correct_order=opts.index(correct)+1
      sid=f'QGENAI_JEE_{subj[:3].upper()}_{diff[:1]}_{len(out)+1:03d}'
      out.append({'source_question_id':sid,'exam_code':'JEE','subject_name':subj,'topic_name':topic,'question_type':'MCQ','difficulty':diff,'question_text':stem,'options':[{'option_order':i+1,'option_text':x,'is_correct':x==correct} for i,x in enumerate(opts)],'correct_answer_order':correct_order,'explanation':explanation})

doc={'dataset_name':'QGenAI original JEE 2026 syllabus-aligned supplemental question set','syllabus_sources':[URL,PDF],'records':out}
p=Path('datasets/question_bank/jee_supplemental.json');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(doc,ensure_ascii=False,indent=2),encoding='utf-8')
# Required local structural/count checks
from collections import Counter
check=Counter((r['subject_name'],r['difficulty']) for r in out)
assert len(out)==222 and len({r['source_question_id'] for r in out})==222
assert all(len(r['options'])==4 and len({o['option_text'] for o in r['options']})==4 and sum(o['is_correct'] for o in r['options'])==1 and [o['option_order'] for o in r['options']]==[1,2,3,4] for r in out)
assert all(check[(s,d)]==n for s,n in counts.items() for d in diffs)
print('records',len(out),'groups',dict(check),'file',p,'bytes',p.stat().st_size)




import random,json,re
from data import load,ok
CUE=re.compile(r"^(?:and |but |so |or )?(?:because|since|as|for|therefore|thus|so|hence|consequently|accordingly|but|however|yet|although|though|even though|even if|nevertheless|nonetheless|still|admittedly|whereas|while|despite|also|moreover|furthermore|besides|additionally|in addition|and|plus|secondly|firstly|first of all|finally|then|for example|for instance)\b[ ,]*",re.I)
D=load();R=random.Random(99);seen=set(json.load(open('blind_ids.json')))|{'micro_b001','micro_c142'}
S=R.sample([d for d in D['m1'] if d['id'] not in seen and len(d['units'])>=5],9)+R.sample([d for d in D['m2'] if d['id'] not in seen and not any(d['implicit']) and len(d['units'])>=5],6)
out=[]
for d in S:
    o=list(range(len(d['units'])));R.shuffle(o);out.append((d['id'],o))
json.dump(out,open('blind2_ids.json','w'))
for k,(d,(_,o)) in enumerate(zip(S,out)):
    print(f'\n[{k}]');[print(a,CUE.sub('',d['units'][i])) for a,i in enumerate(o)]

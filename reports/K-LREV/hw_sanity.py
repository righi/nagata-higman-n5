# Independent sanity check of the K-D14 lift recursion (exact rationals). Small cases only.
from fractions import Fraction as Fr
from itertools import permutations
import random
def E(i,j,vec):  # change one letter j -> i, summed over positions
    out={}
    for w,c in vec.items():
        for q,x in enumerate(w):
            if x==j:
                w2=w[:q]+(i,)+w[q+1:]; out[w2]=out.get(w2,0)+c
    return {w:c for w,c in out.items() if c}
def add(a,b,s=1):
    o=dict(a)
    for w,c in b.items(): o[w]=o.get(w,0)+s*c
    return {w:c for w,c in o.items() if c}
def nullspace(rows,n):
    R=[[Fr(x) for x in r] for r in rows]; piv=[]; r0=0
    for c in range(n):
        p=next((i for i in range(r0,len(R)) if R[i][c]),None)
        if p is None: continue
        R[r0],R[p]=R[p],R[r0]; inv=1/R[r0][c]; R[r0]=[x*inv for x in R[r0]]
        for i in range(len(R)):
            if i!=r0 and R[i][c]:
                f=R[i][c]; R[i]=[x-f*y for x,y in zip(R[i],R[r0])]
        piv.append(c); r0+=1
    basis=[]
    for c in range(n):
        if c in piv: continue
        v=[Fr(0)]*n; v[c]=Fr(1)
        for i,pc in enumerate(piv): v[pc]=-R[i][c]
        basis.append(v)
    return basis
def hw_vectors(mu,l):
    # random HW vector of weight mu: random combination of polytabloid-like antisymmetrised words via kernel
    d=sum(mu); letters=[i+1 for i in range(len(mu)) for _ in range(mu[i])]
    words=sorted(set(permutations(letters)))
    idx={w:k for k,w in enumerate(words)}
    rows=[]
    for i in range(1,l):
        img={}
        for k,w in enumerate(words):
            for w2,c in E(i,i+1,{w:1}).items(): img.setdefault(w2,{})[k]=c
        for w2,r in img.items(): rows.append([r.get(k,0) for k in range(len(words))])
    return [{words[k]:v for k,v in enumerate(b) if v} for b in nullspace(rows,len(words))]
def lift(h,mu,a,l):
    mu=list(mu)+[0]*(l-len(mu)); A=a-1
    u={a:h}
    for b in range(a-1,0,-1):
        D=(mu[b-1]-b)-(mu[A]-a)-1; assert D>=1
        s={}
        for c in range(b+1,a+1): s=add(s,E(c,b,u[c]))
        u[b]={w:-c/D for w,c in s.items()}
    v={}
    for b,ub in u.items():
        for w,c in ub.items(): v[w+(b,)]=v.get(w+(b,),0)+c
    return v
ok=0
for mu,l in [((2,1),3),((3,1),3),((2,2),3),((2,1,1),4),((3,2,1),4),((2,2,1),4)]:
    for h in hw_vectors(mu,l):
        for a in range(1,l+1):
            m=list(mu)+[0]*(l-len(mu))
            if a>1 and m[a-2]==m[a-1]: continue
            if a-1<len(m) and (a==1 or True):
                lam=m[:]; lam[a-1]+=1
                if any(lam[i]<lam[i+1] for i in range(l-1)): continue
            v=lift(h,mu,a,l)
            assert v, "zero lift"
            for i in range(1,l):
                assert not E(i,i+1,v), (mu,a,i)
            ok+=1
print("HW lift checks passed:",ok)
def isprime(n): return n>1 and all(n%k for k in range(2,int(n**.5)+1))
print("32003 prime:",isprime(32003)," 31991 prime:",isprime(31991))

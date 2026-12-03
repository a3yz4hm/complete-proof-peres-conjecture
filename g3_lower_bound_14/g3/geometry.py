def verts(mask):
 return [i for i in range(mask.bit_length()) if mask >> i & 1]
from math import gcd
from functools import reduce
zero={};one={(0,0):1}
def prod(p,q):
 r={}
 for (i,j),v in p.items():
  for (k,l),w in q.items():
   t=i+k,j+l;r[t]=r.get(t,0)+v*w
 return {k:v for k,v in r.items() if v}
def add(p,q,s=1):
 r=p.copy()
 for k,v in q.items():r[k]=r.get(k,0)+s*v
 return {k:v for k,v in r.items() if v}
def cross(x,y):return [add(prod(x[(i+1)%3],y[(i+2)%3]),prod(x[(i+2)%3],y[(i+1)%3]),-1) for i in range(3)]
def dot(x,y):return reduce(add,(prod(a,b) for a,b in zip(x,y)),{})
def norm(u):
 w=[k for p in u for k in p]
 if not w:return u
 a=min(x for x,y in w);b=min(y for x,y in w);g=reduce(gcd,(v for p in u for v in p.values()),0)
 return [{(x-a,y-b):v//g for (x,y),v in p.items()} for p in u]
def sign(p):
 if not p:return False
 def yes(q):return min(q.values())>0 or max(q.values())<0
 if yes(p):return True
 if len(p)>150:return False
 for _ in range(5):
  q=p
  for _ in range(5):
   if yes(q):return True
   q=add(q,{(i,j+2):v for (i,j),v in q.items()})
  p=add(p,{(i+2,j):v for (i,j),v in p.items()})
 return False
def prune(t):
 g,tr,pa=t;n=len(g);h=[{(1,0):1},{(0,1):1},one];bases=tr+[1<<i|1<<j for i in range(n) for j in range(i) if (g[i]>>j&1) and not(g[i]&g[j]) and (1<<i|1<<j) not in pa]
 for base in bases:
  known={k:[one if i==j else zero for j in range(3)] for i,k in enumerate(verts(base))}
  pairs={i:next(j for j in verts(p) if i!=j) for p in pa for i in verts(p)}
  while True:
   old=len(known)
   for i in range(n):
    if i in known:continue
    if pairs.get(i) in known:
     u=known[pairs[i]];w=norm(cross(cross(u,h),u))
    else:
     adj=[k for k in known if g[i]>>k&1]
     if len(adj)<2:continue
     w=norm(cross(known[adj[0]],known[adj[1]]))
    if not any(w):return True
    known[i]=w
   if len(known)==old:break
  for i,u in known.items():
   if not dot(u,h):return True
   for j,v in known.items():
    if j>=i:continue
    if g[i]>>j&1 and sign(dot(u,v)):return True
    c=cross(u,v)
    if not any(c):return True
    if pairs.get(i)==j and sign(dot(c,h)):return True
 return False

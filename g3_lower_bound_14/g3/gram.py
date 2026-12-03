import sympy as sy
import itertools as it
from geometry import verts
from sympy.polys.matrices import DomainMatrix as DM
def rref(x):
 a,p=DM.from_Matrix(x).to_field().rref();return a.to_Matrix(),p
def parametrise(eq,n):
 rr,piv=rref(sy.Matrix(eq));free=[i for i in range(n) if i not in piv];sol=sy.zeros(n,len(free)+1)
 if n in piv:return None
 for i,row in enumerate(piv):
  sol[row,0]=rr[i,n]
  for k,j in enumerate(free):sol[row,k+1]=-rr[i,j]
 for k,j in enumerate(free):sol[j,k+1]=1
 return sol
def rep(t,im=False):
 g,tri,pa=t;n=len(g);base=verts(tri[0]);cols=[j for j in range(n) if j not in base]+base
 # Represent h as sum of the three basis projections, leave the three as free columns.
 C=sy.Matrix([[int(c>>j&1)-int(j in base) for j in cols] for c in tri+pa])
 rr,piv=rref(C);free=[i for i in range(n) if i not in piv];m=len(free);Y=sy.zeros(n+1,m)
 for k,j in enumerate(free):Y[cols[j],k]=1
 for k,j in enumerate(piv):
  for a,u in enumerate(free):Y[cols[j],a]=-rr[k,u]
 Y[n,:]=sum((Y[j,:] for j in base),sy.zeros(1,m));uv=list(it.combinations(range(m),2) if im else it.combinations_with_replacement(range(m),2))
 yn=[list(row) for row in Y.tolist()];mask=[{i for i in range(m) if row[i]} for row in yn];idx={p:k for k,p in enumerate(uv)}
 from functools import lru_cache
 @lru_cache(None)
 def gram(i,j):
  a=sy.zeros(1,len(uv))
  for l in mask[i]:
   for r in mask[j]:
    if im and l==r:continue
    a[idx[min(l,r),max(l,r)]]+=(-1 if im and r<l else 1)*yn[i][l]*yn[j][r]
  return a
 eq=[[*gram(n,n),0 if im else 1]]
 for i in range(n):
  eq.append([*(gram(i,n)-gram(i,i)),0])
  for j in range(i):
   if g[i]>>j&1:eq.append([*gram(i,j),0])
 s=parametrise(eq,len(uv))
 if s is None:return None
 B=[];Q=[]
 for q in range(s.cols):
  b=sy.zeros(m)
  for k,(i,j) in enumerate(uv):
   b[i,j]=s[k,q];b[j,i]=s[k,q]*(-1 if im else 1)
  B.append(b);Q.append(Y*b*Y.T)
 return B,Q,base

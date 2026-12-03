from gram import rep
import sympy as sp

def rational(value):
    """Parse an exact, finite rational or reject malformed certificate data."""
    try:
        result = sp.Rational(value)
    except (TypeError, ValueError, ZeroDivisionError, sp.SympifyError) as error:
        raise ValueError('expected an exact finite rational') from error
    if not isinstance(result, sp.Rational):
        raise ValueError('expected an exact finite rational')
    return result

def event_indices(args, count, n, distinct=False):
    if len(args) != count or any(type(i) is not int or not 0 <= i < n for i in args):
        raise ValueError('invalid event indices')
    if distinct and args[0] == args[1]:
        raise ValueError('distinct events require different indices')

def row(tag,B,Q,t):
 g,tr,pa=t
 if not isinstance(tag,(list,tuple)) or not tag:
  raise ValueError('invalid certificate row tag')
 op,*args=tag
 if op=='cut':
  if len(args)!=B[0].rows:
   raise ValueError('cut vector has the wrong dimension')
  v=sp.Matrix([rational(value) for value in args]);return [(v.T*b*v)[0] for b in B],False
 if op=='positive':
  event_indices(args,1,len(g));i=args[0]
  return [q[i,i] for q in Q],True
 if op in ('distinct','slack'):
  event_indices(args,2,len(g),distinct=True);i,j=args
  if op=='distinct':return [q[i,i]+q[j,j]-2*q[i,j] for q in Q],True
  if g[i]>>j&1 and (1<<i|1<<j) not in pa:
   return [int(k==0)-q[i,i]-q[j,j] for k,q in enumerate(Q)],True
 raise ValueError(tag)
def verify(t,cert):
 data=rep(t)
 if data is None:return cert=='inconsistent'
 if not isinstance(cert,list):return False
 B,Q,_=data;s=[sp.S.Zero]*len(B);strict=False
 for term in cert:
  if not isinstance(term,(list,tuple)) or len(term)!=2:
   raise ValueError('a certificate term must contain a row tag and a multiplier')
  tag,coef=term
  w=rational(coef)
  if w<=0:return False
  v,h=row(tag,B,Q,t);strict|=h
  s=[a+w*b for a,b in zip(s,v)]
 return all(a==0 for a in s[1:]) and (s[0]<0 or (strict and s[0]==0))

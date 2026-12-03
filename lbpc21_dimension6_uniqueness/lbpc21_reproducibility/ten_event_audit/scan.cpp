#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>
using U=uint64_t;
using namespace std;
int n,full;
int g[10],ng[10],cs[40],ss[40],nc,ns,lo[40][10]; U req[54],ban[40]; int nr; 
string row;
long long input,screen,emit;
int bit(int x){return __builtin_ctz(x);}
int bits(int x){return __builtin_popcount(x);}
void bk(int *a,int S,int P,int X,int*dest,int& n){
 if(!(P|X)){dest[n++]=S;return;}
 int v=bit(P|X);
 for(int q=P&~a[v];q;q&=q-1){
  int u=bit(q),b=1<<u;
  bk(a,S|b,P&a[u],X&a[u],dest,n);P^=b;X|=b;
 }
}
void visit(U sel,U allowed){
 U best=0; int w=64;
 for(int i=0;i<nr;i++)if(!(sel&req[i])){
  U candidates=allowed&req[i];
  int d=__builtin_popcountll(candidates);if(!d)return;
  if(d<w){best=candidates;w=d;}
 }
 if(!best){
  for(U s=sel;s;s&=s-1){U rem=sel^(s&-s);bool necessary=false;
   for(int i=0;i<nr;i++)if(!(req[i]&rem)){necessary=true;break;}
   if(!necessary)return;
  }
  int graph[10]={};
  for(U s=sel;s;s&=s-1){int c=__builtin_ctzll(s);for(int i=0;i<n;i++)graph[i]|=lo[c][i];}
  for(int i=0;i<n;i++)for(int j=0;j<n;j++)if(graph[j]&(1<<i))graph[j]|=graph[i];
  for(int i=0;i<n;i++)if(graph[i]&(1<<i))return;
  ++emit;cout<<row;for(U s=sel;s;s&=s-1)cout<<' '<<cs[__builtin_ctzll(s)];cout<<'\n';return;
 }
 while(best){U b=best&-best;best-=b;allowed&=~b;visit(sel|b,allowed&~ban[__builtin_ctzll(b)]);}
}
int main(){ios::sync_with_stdio(false);cin.tie(nullptr);
 while(getline(cin,row)){
  n=int(row[0])-63;if(n<3||n>10||row.size()!=1+(n*(n-1)/2+5)/6)abort();full=(1<<n)-1;input++;
  fill(g,g+10,0);int k=0;
  for(int j=1;j<n;j++)for(int i=0;i<j;i++,k++)if((row[1+k/6]-63)&(32>>(k%6))){g[i]|=1<<j;g[j]|=1<<i;}
  bool easy=false;
  for(int i=0;i<n;i++){ng[i]=full^(g[i]|1<<i);int R=ng[i];while(R&&!(g[bit(R)]&ng[i]))R&=R-1;if(!R){easy=true;break;}}
  if(easy)continue;
  nc=ns=0;bk(g,0,full,0,cs,nc);bk(ng,0,full,0,ss,ns);
  assert(nc<40&&ns<40);
  nr=0;bool valid=true;
  for(int s=0;s<ns;s++){
   U clause=0;for(int c=0;c<nc;c++)if(!(cs[c]&ss[s]))clause|=1ULL<<c;
   if(!clause){valid=false;break;}req[nr++]=clause;
  }
  if(!valid)continue;
  for(int i=0;i<n;i++){U clause=0;for(int c=0;c<nc;c++)if(cs[c]&(1<<i))clause|=1ULL<<c;req[nr++]=clause;}
  screen++;
  for(int c=0;c<nc;c++){
   ban[c]=0;for(int i=0;i<n;i++){
    int other=cs[c]&~g[i];
    lo[c][i]=(!(cs[c]&(1<<i))&&bits(other)==1)?other:0;
   }
  }
  for(int c=0;c<nc;c++)for(int d=0;d<c;d++){
   bool conflict=false; for(int i=0;i<n;i++)if(lo[c][i]&&(lo[d][bit(lo[c][i])]&(1<<i)))conflict=true;
   if(conflict){ban[c]|=1ULL<<d;ban[d]|=1ULL<<c;}
  }
  visit(0,(1ULL<<nc)-1);
 }cerr<<input<<' '<<screen<<' '<<emit<<'\n';
}

#include <bits/stdc++.h>
using namespace std;
using Graph=vector<int>;
using Key=basic_string<unsigned short>;
int bit(int m){return __builtin_ctz(m);}
int size(int m){return __builtin_popcount((unsigned)m);}
struct KeyHash { size_t operator()(Key const& k)const{size_t h=0;for(int x:k)h=h*65599+x;return h;}};
Key canon(const Graph &g, vector<int> p){
 for(;;){vector<int> q;for(int s:p){if(!(s&(s-1))){q.push_back(s);continue;}map<Key,int> groups;
 for(int z=s;z;z&=z-1){int i=bit(z);Key sig;for(int t:p)sig.push_back(size(g[i]&t));groups[sig]|=1<<i;}for(auto &kv:groups)q.push_back(kv.second);}
 if(q.size()==p.size())break;p.swap(q);}
 int k=0;for(;k<(int)p.size();k++)if(size(p[k])>1)break;
 if(k==(int)p.size()){Key key;for(int j=0;j<k;j++){int mask=0;for(int i=0;i<j;i++)if(g[bit(p[j])]&p[i])mask|=1<<i;key.push_back(mask);}return key;}
 Key best;int prev=0;for(int z=p[k];z;z&=z-1){int b=z&-z,i=bit(b);bool skip=false;for(int s=prev;s;s&=s-1){int j=bit(s);if(!((g[i]^g[j])&~(b|1<<j)))skip=true;}
 if(skip)continue;prev|=b;auto q=p;q[k]^=b;q.insert(q.begin()+k,b);auto key=canon(g,q);if(best.empty()||key<best)best=key;}return best;
}
Key canon(const Graph&g){map<int,int> m;for(int i=0;i<(int)g.size();i++)m[size(g[i])]|=1<<i;vector<int>p;for(auto x:m)p.push_back(x.second);return canon(g,p);}
Graph decode(const Key&k){Graph g(k.size());for(int j=0;j<(int)g.size();j++){g[j]|=k[j];for(int i=0;i<j;i++)if(k[j]>>i&1)g[i]|=1<<j;}return g;}
bool color(const Graph&g,const vector<int>&c,int avail,int ones){
 int b=0,v=99;for(int s:c)if(!(s&ones)){int t=s&avail;if(!t)return false;if(size(t)<v){v=size(t);b=t;}}if(!b)return true;
 for(;b;b&=b-1){int i=bit(b);if(color(g,c,avail&~(g[i]|1<<i),ones|1<<i))return true;}return false;
}
struct Scan{
 int n,F;Graph g,pe;vector<int> tri,pairs;long long &ng,&nc,&nu;ostream& out;
 void match(int rem,int covered){
 if(rem){int i=bit(rem),b=1<<i;rem^=b;if(covered&b)match(rem,covered);for(int s=pe[i]&rem;s;s&=s-1){int t=s&-s;pairs.push_back(b|t);match(rem^t,covered|b|t);pairs.pop_back();}return;}
 if(covered!=F)return;auto c=tri;c.insert(c.end(),pairs.begin(),pairs.end());if(color(g,c,F,0))return;nc++;
 Graph less(n);for(int s:pairs)for(int z=s;z;z&=z-1){int i=bit(z),m=s^(1<<i);for(int x=g[i]&~m;x;x&=x-1)less[bit(x)]|=m;}
 for(int i=0;i<n;i++)for(int j=0;j<n;j++)if(less[j]>>i&1)less[j]|=less[i];for(int i=0;i<n;i++)if(less[i]>>i&1)return;nu++;
 for(auto a:{g,tri,pairs}){for(int x:a)out<<x<<' ';out<<'|';}out<<'\n';
 }
 void run(){int covered=0;for(int x:g)if(size(x)<2)return;int s=1;for(;;){int m=s;for(int x=s;x;x&=x-1)m|=g[bit(x)];if(m==s)break;s=m;}if(s!=F)return;ng++;
 pe.assign(n,0);for(int i=0;i<n;i++)for(int j=i+1;j<n;j++)if(g[i]>>j&1){int u=g[i]&g[j];if(!u){pe[i]|=1<<j;pe[j]|=1<<i;}else if(bit(u)>j){int c=u|1<<i|1<<j;tri.push_back(c);covered|=c;}}if(!tri.empty())match(F,covered);}
};
int main(int argc, char** argv){if(argc!=2)return 2;string dest=argv[1];unordered_set<Key,KeyHash> prev={Key(1,0)};
 for(int n=2;n<=13;n++){unordered_set<Key,KeyHash> next;int last=n-1,all=(1<<last)-1;
 for(const auto&key:prev){auto g=decode(key);int md=n,deg[16]{},conf[16]{};for(int i=0;i<last;i++){deg[i]=size(g[i]);md=min(md,deg[i]);for(int j=0;j<last;j++)if(i!=j&&(g[i]&g[j]))conf[i]|=1<<j;}
 auto grow=[&](auto&&self,int m,int rem,int d)->void{bool ok=true;for(int i=0;i<last;i++)if(deg[i]+(m>>i&1)<d)ok=false;
 if(ok){auto h=g;h.push_back(m);for(int z=m;z;z&=z-1)h[bit(z)]|=1<<last;next.insert(canon(h));}
 if(d==md+1)return;while(rem){int b=rem&-rem;rem^=b;self(self,m|b,rem&~conf[bit(b)],d+1);}};grow(grow,0,all,0);}
 prev.swap(next);long long ng=0,nc=0,nu=0;ofstream out(dest+"/cases"+to_string(n));for(auto &k:prev)Scan{n,(1<<n)-1,decode(k),{},{},{},ng,nc,nu,out}.run();cerr<<n<<" "<<prev.size()<<" "<<ng<<" "<<nc<<" "<<nu<<endl;}
}

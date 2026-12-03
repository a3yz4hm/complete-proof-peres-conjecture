#include <iostream>
#include <sstream>
#include <algorithm>
#include <numeric>
#include <cassert>
#include <cstdlib>
#include <map>
using namespace std;using I=long long; constexpr int N=70;
int n,d,ix[11][11];I basis[N][N],r[N],pivot[N];
long long tests=0;
void reduce_gcd(I*a,int p){
 I g=0;for(int i=p;i<d;i++)g=gcd(g,a[i]);if(!g)return;
 if(g!=1)for(int i=p;i<d;i++)a[i]/=g;
}
void zero(I*a,int j){if(!a[j]||!pivot[j])return; I div=gcd(a[j],pivot[j]),m=a[j]/div,n=pivot[j]/div;
 for(int i=0;i<d;i++){__int128 x=(__int128)a[i]*n-(__int128)basis[j][i]*m;if(x<=-((__int128)1<<60)||x>=((__int128)1<<60))abort();a[i]=x;}reduce_gcd(a,0);
}
void addrow(){
 for(int j=0;j<d;j++)if(r[j]){if(pivot[j]){zero(r,j);}else{
 reduce_gcd(r,j);if(r[j]<0)for(int t=j;t<d;t++)r[t]=-r[t];copy(r,r+d,basis[j]);pivot[j]=r[j];break;}}
 fill(r,r+d,0);
}
void term(int i,int j,int v){if(ix[i][j]>=0)r[ix[i][j]]+=v;}
bool fixedBad(int i,int j){
 // positive norm of y_i or y_i-y_j, original lhs remains times positive scale.
 fill(r,r+d,0);term(i,i,1);if(j>=0){term(j,j,1);term(i,j,-2);}
 for(int k=0;k<d-1;k++){if(!r[k])continue;if(pivot[k])zero(r,k);else return false;}
 return r[d-1]<=0;
}
int main(){std::string line,code;map<string,int>counts; while(getline(cin,line)){istringstream s(line);s>>code;n=int(code[0])-63;if(n<3||n>10)abort();d=0;int k=0;for(int i=0;i<n;i++)ix[n][i]=ix[i][n]=ix[i][i]=d++;
 for(int j=1;j<n;j++)for(int i=0;i<j;i++,k++)ix[i][j]=ix[j][i]=((code[1+k/6]-63)&(32>>(k%6)))?-1:d++;
 ix[n][n]=d++;fill(pivot,pivot+d,0);fill(r,r+d,0);
 int c;while(s>>c){for(int j=0;j<=n;j++){
  for(int i=0;i<n;i++)if(c&(1<<i))term(i,j,1);
  term(j,n,-1);addrow();
 }}
 if(pivot[d-1]){counts["inconsistent"]++;continue;}
 bool bad=false;
 for(int i=0;i<n&&!bad;i++)for(int j=-1;j<i&&!bad;j++)bad=fixedBad(i,j);
 if(bad){counts["norm"]++;continue;}
 int freeDim=count(pivot,pivot+d-1,0);
 counts[to_string(freeDim)]++;cout<<line<<" | "<<freeDim<<'\n';
 }for(auto a:counts)cerr<<a.first<<" "<<a.second<<"\n";
}

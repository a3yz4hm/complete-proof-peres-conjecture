// Independent combinatorial check for the three-dimensional GHZ lemma.
// Input: graph6 stream of C4-free graphs. Output: colored marked-graph encodings
// (the original vertices first, followed by a marker on each selected pair).
#include <algorithm>
#include <array>
#include <bit>
#include <iostream>
#include <string>
#include <vector>

using Mask = unsigned;
int n;
std::array<Mask, 16> adjacent{};
std::vector<Mask> triangles, matching;
Mask all;
int first(Mask v){return std::countr_zero(v);}
std::vector<Mask> independent_sets;
void gen_independent(Mask remaining, Mask chosen){
    if(!remaining) {independent_sets.push_back(chosen);return;}
    int u=first(remaining); Mask b=1u<<u;
    gen_independent(remaining^b,chosen);
    gen_independent((remaining^b)&~adjacent[u],chosen|b);
}
void emit(){
    int k=n+matching.size(); std::string s(1,char(63+k)); int accum=0,bits=0;
    for(int j=1;j<k;++j)for(int i=0;i<j;++i){
        int bit=j<n ? ((adjacent[j]>>i)&1) : (i<n && (matching[j-n]&(1u<<i)));
        accum=2*accum+bit;
        if(++bits==6){s.push_back(char(accum+63));bits=accum=0;}
    }
    if(bits)s.push_back(char(63+(accum<<(6-bits))));
    std::cout<<s<<'\n';
}
void evaluate(){
    std::array<Mask,16> less{};
    for(Mask m:matching)for(Mask k=m;k;k&=k-1){
        int a=first(k); Mask b=m^(1u<<a);
        for(Mask t=adjacent[a]&~b;t;t&=t-1)less[first(t)]|=b;
    }
    for(int z=0;z<n;++z)for(int i=0;i<n;++i)if(less[i]&(1u<<z))less[i]|=less[z];
    for(int i=0;i<n;++i)if(less[i]&(1u<<i))return;
    for(Mask transversal:independent_sets){
        bool hits=true;
        for(Mask pair:matching)if(!(pair&transversal)){hits=false;break;}
        if(hits)return;
    }
    for(Mask l:triangles)for(Mask r:triangles)if(l!=r){
        Mask p[3],q[3];int i=0;
        for(Mask m=l;m;m&=m-1)p[i++]=m&-m;
        i=0;for(Mask m=r;m;m&=m-1)q[i++]=m&-m;
        do{
            bool dominates=true;
            for(int a=0;a<3;++a)if(p[a]!=q[a] && !(less[first(p[a])] & q[a]))dominates=false;
            if(dominates)return;
        }while(std::next_permutation(q,q+3));
    }
    emit();
}
void mark(Mask todo,Mask outside){
    if(!todo){if(!outside)evaluate();return;}
    // A required vertex outside every triangle must receive a pair.
    int u=first(outside?outside:todo);
    Mask bit=1u<<u;
    if(!(outside&bit))mark(todo^bit,outside);
    for(Mask v=todo&adjacent[u];v;v&=v-1){
        int w=first(v);
        if(adjacent[w]&adjacent[u])continue;
        Mask pair=bit|(1u<<w);
        matching.push_back(pair);
        mark(todo&~pair,outside&~pair);
        matching.pop_back();
    }
}
int main(){
    std::string s;
    while(std::getline(std::cin,s)){
        n=s.at(0)-63;if(n>13||n<3)return 2;
        adjacent.fill(0);triangles.clear();matching.clear();all=(1u<<n)-1;
        int pos=0;
        for(int j=1;j<n;++j)for(int i=0;i<j;++i,++pos)
            if(((s.at(1+pos/6)-63)>>(5-pos%6))&1){adjacent[i]|=1u<<j;adjacent[j]|=1u<<i;}
        Mask covered=0;
        for(int a=0;a<n;++a)for(int b=0;b<a;++b)if((adjacent[a]>>b)&1)
            for(Mask c=adjacent[a]&adjacent[b]&((1u<<b)-1);c;c&=c-1){
                Mask tri=(1u<<a)|(1u<<b)|(c&-c);triangles.push_back(tri);covered|=tri;
            }
        if(triangles.empty())continue;
        independent_sets.clear();gen_independent(all,0);
        std::erase_if(independent_sets,[](Mask s){for(Mask tri:triangles)if(!(s&tri))return true;return false;});
        mark(all,all&~covered);
    }
}

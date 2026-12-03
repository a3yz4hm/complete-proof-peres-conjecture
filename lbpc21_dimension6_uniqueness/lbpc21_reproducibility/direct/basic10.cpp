#include "nauty.h"
#include <algorithm>
#include <bit>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <string>
#include <unordered_set>
#include <vector>

using Mask = std::uint32_t;
using Graph = std::vector<Mask>;
constexpr int dimension = 6;
constexpr int degree_limit = 10;
int order_cap = 21;

Mask vertex_bit(int i) { return Mask{1} << i; }
Mask all(int n) { return vertex_bit(n)-1; }

std::string canonical(const Graph& g) {
    graph input[21], output[21];
    int labeling[21], partition[21], orbits[21];
    DEFAULTOPTIONS_GRAPH(options);
    options.getcanon = TRUE;
    statsblk stats;
    const int n = g.size();
    for(int v=0; v<n; ++v) {
        input[v]=0;
        for(Mask m=g[v]; m; m &= m-1) ADDELEMENT(input+v,std::countr_zero(m));
    }
    densenauty(input,labeling,partition,orbits,&options,&stats,1,n,output);
    std::string result(n*(n-1)/2/8+1,0);
    int pos=0;
    for(int j=1;j<n;++j)
        for(int i=0;i<j;++i,++pos)
            if (ISELEMENT(output+j,i)) result[pos/8] |= static_cast<char>(1u << (pos%8));
    return result;
}

Graph decode(const std::string& s,int n) {
    Graph g(n);
    int pos=0;
    for(int j=1;j<n;++j)
        for(int i=0;i<j;++i,++pos)
            if ((static_cast<unsigned char>(s[pos/8])>>(pos%8))&1) {
                g[i]|=vertex_bit(j);
                g[j]|=vertex_bit(i);
            }
    return g;
}

bool geometry(const Graph& g) {
    const int n=g.size();
    auto choose=[&](auto&& choose, Mask clique, Mask free, int needed) -> bool {
        if (needed==0) {
            for(Mask pool=all(n)&~clique;pool;pool&=pool-1)
                if(std::popcount(g[std::countr_zero(pool)]&clique)>=5) return false;
            return true;
        }
        while (std::popcount(free)>=needed) {
            int v=std::countr_zero(free);
            free^=vertex_bit(v);
            if(!choose(choose,clique|vertex_bit(v),free&g[v],needed-1)) return false;
        }
        return true;
    };
    return choose(choose,0,all(n),dimension);
}

#include "extension.inc"

int main(int argc,char**argv) {
    if(argc>1) order_cap=std::stoi(argv[1]);
    const int round_limit=argc>2?std::stoi(argv[2]):100;
    if(order_cap<6||order_cap>21)return 2;
    nauty_check(WORDSIZE,1,order_cap,NAUTYVERSIONID);
    std::vector<std::unordered_set<std::string>> visited(order_cap+1);
    struct Node { int n; std::string code; };
    std::vector<Node> level;
    Graph basis(6);
    for(int i=0;i<6;++i) basis[i]=all(6)^vertex_bit(i);
    auto code=canonical(basis);
    level.push_back({6,code});
    visited[6].insert(code);
    unsigned long long tried=0, geometric_failures=0;
    auto start=std::chrono::steady_clock::now();
    for(int round=1; !level.empty()&&round<=round_limit;++round) {
        std::cerr<<"round "<<round<<", states "<<level.size()<<", order "<<order_cap
            <<" states "<<visited[order_cap].size()<<", expansions "<<tried
            <<", geometry rejections "<<geometric_failures<<", seconds "
            <<std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count()<<'\n';
        std::vector<Node> next;
        for(const auto& node:level) {
            const Graph g=decode(node.code,node.n);
            const int n=node.n;
            auto select=[&](auto&& select, Mask chosen, Mask free,int left,int added)->void {
                if(!left) {
                    const Mask clique=chosen|(all(n+added)^all(n));
                    Graph candidate=g; candidate.resize(n+added,0);
                    bool change=added;
                    for(Mask m=clique; m; m&=m-1) {
                        int v=std::countr_zero(m);
                        Mask row=candidate[v]|(clique^vertex_bit(v));
                        if(std::popcount(row)>degree_limit) return;
                        change|=row!=candidate[v];
                        candidate[v]=row;
                    }
                    if(!change)return;
                    ++tried;
                    if(!geometry(candidate)) {++geometric_failures;return;}
                    const auto new_code=canonical(candidate);
                    if(visited[n+added].insert(new_code).second)
                        next.push_back({n+added,new_code});
                    return;
                }
                while(std::popcount(free)>=left) {
                    int v=std::countr_zero(free);
                    free^=vertex_bit(v);
                    if(std::popcount(g[v])+added>degree_limit)continue;
                    if(std::popcount(g[v]&~(chosen|free))+5>degree_limit)continue;
                    // A chosen vertex has at most five old neighbors outside the new context.
                    const Mask enlarged=chosen|vertex_bit(v);
                    const Mask excluded=all(n)&~(enlarged|free);
                    bool possible=true;
                    for(Mask m=enlarged;m;m&=m-1)
                        if(std::popcount(g[std::countr_zero(m)]&excluded)>5)possible=false;
                    if(possible)select(select,enlarged,free,left-1,added);
                }
            };
            for(int added=0; added<=dimension&&n+added<=order_cap;++added)
                select(select,0,all(n),dimension-added,added);
        }
        level.swap(next);
    }
    std::cerr<<"pending "<<level.size()<<'\n';
    for(int n=6;n<=order_cap;++n)std::cerr<<n<<" "<<visited[n].size()<<'\n';
    if (!level.empty()) return 3;
    {
        std::vector<std::string> root_codes(visited[order_cap].begin(),visited[order_cap].end());
        std::sort(root_codes.begin(),root_codes.end());
        std::ofstream roots_out("roots.txt");
        for(const auto& code:root_codes) {
            const auto graph=decode(code,order_cap);
            for(Mask row:graph) roots_out<<row<<' ';
            roots_out<<'\n';
        }
    }
    if(argc>3) extend_all(visited[order_cap],order_cap,std::stoi(argv[3]));
}

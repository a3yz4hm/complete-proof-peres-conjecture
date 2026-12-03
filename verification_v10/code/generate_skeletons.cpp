// Independent finite clique-union generator for the v10 basic-graph premise.
// Build: g++ -std=c++17 -O3 generate_skeletons.cpp -o generate_skeletons $(pkg-config --cflags --libs libnauty)
// Every augmentation picks 0..4 existing vertices and 4-k new vertices.
// There is deliberately no connectedness condition, and order-18 states are
// still augmented using four existing vertices. Only sound hereditary rules
// are used. Output contains one canonical graph6 record per accepted graph.
#include <nauty.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <functional>
#include <iostream>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <unordered_set>
#include <vector>

struct Graph {
    int n = 0;
    std::array<uint32_t, 18> adj{};
    void edge(int a, int b) { adj[a] |= 1u << b; adj[b] |= 1u << a; }
    int degree(int a) const { return __builtin_popcount(adj[a]); }
};

Graph decode(const std::string& s) {
    if (s.empty() || s[0] < 63 || s[0] > 81) throw std::runtime_error("expected graph6 order<=18");
    Graph g; g.n = s[0] - 63;
    if (s.size() != 1 + (g.n * (g.n-1) / 2 + 5) / 6) throw std::runtime_error("invalid graph6 length");
    int bit = 0;
    for (int j=1; j<g.n; ++j) for (int i=0; i<j; ++i,++bit)
        if ((static_cast<unsigned char>(s[1+bit/6])-63) & (1 << (5-bit%6))) g.edge(i,j);
    return g;
}

std::string encode(const Graph& g) {
    std::string s(1 + (g.n*(g.n-1)/2+5)/6, '?'); s[0] = char(g.n+63);
    int bit=0;
    for (int j=1;j<g.n;++j) for (int i=0;i<j;++i,++bit)
        if (g.adj[i]&(1u<<j)) s[1+bit/6] = char(s[1+bit/6] + (1 << (5-bit%6)));
    return s;
}

std::string canonical(Graph& g) {
    graph dense[18]{}, canon[18]{};
    int lab[18],ptn[18],orbits[18];
    for(int i=0;i<g.n;++i) for(int j=0;j<g.n;++j) if(g.adj[i]&(1u<<j)) ADDELEMENT(&dense[i],j);
    static DEFAULTOPTIONS_GRAPH(options);
    options.getcanon=TRUE;
    statsblk stats;
    densenauty(dense,lab,ptn,orbits,&options,&stats,1,g.n,canon);
    g.adj.fill(0);
    for(int i=0;i<g.n;++i) for(int j=0;j<g.n;++j) if(ISELEMENT(&canon[i],j)) g.adj[i]|=1u<<j;
    return encode(g);
}

std::vector<Graph> load_obstructions(const std::string& path) {
    std::ifstream input(path); if(!input)throw std::runtime_error("cannot read obstruction file");
    std::stringstream buffer; buffer<<input.rdbuf();std::string json=buffer.str();
    std::regex pattern("\\\"graph6\\\"\\s*:\\s*\\\"([^\\\"]*)\\\"");
    std::vector<Graph> out;
    for(std::sregex_iterator it(json.begin(),json.end(),pattern),end;it!=end;++it)out.push_back(decode((*it)[1]));
    if(out.size()!=13)throw std::runtime_error("expected exactly thirteen obstruction graphs");
    return out;
}

// Non-induced injective edge-preserving matching. At each level choose the
// smallest remaining candidate set, preferring already constrained vertices.
bool embeds(const Graph& p,const Graph& g) {
    if(p.n>g.n)return false;
    std::array<uint32_t,18> initial{};
    std::array<int,18> map;map.fill(-1);
    for(int i=0;i<p.n;++i)for(int j=0;j<g.n;++j)if(g.degree(j)>=p.degree(i))initial[i]|=1u<<j;
    for(int i=0;i<p.n;++i)if(!initial[i])return false;
    std::function<bool(int,uint32_t)> visit=[&](int count,uint32_t used){
        if(count==p.n)return true;
        int choice=-1,best=100,best_touch=-1;uint32_t candidates=0;
        for(int i=0;i<p.n;++i)if(map[i]<0){
            uint32_t cand=initial[i]&~used;int touch=0;
            uint32_t neighbors=p.adj[i];
            while(neighbors){int j=__builtin_ctz(neighbors);neighbors&=neighbors-1;if(map[j]>=0){cand&=g.adj[map[j]];++touch;}}
            int size=__builtin_popcount(cand);if(!size)return false;
            if(size<best || (size==best&&touch>best_touch)){choice=i;best=size;best_touch=touch;candidates=cand;}
        }
        while(candidates){int v=__builtin_ctz(candidates);candidates&=candidates-1;map[choice]=v;
            if(visit(count+1,used|(1u<<v)))return true;
        }
        map[choice]=-1;return false;
    };
    return visit(0,0);
}

// If a triangle has two common neighbors, two distinct K4s share three
// vertices. This also rules out K5, whether or not the neighbors are adjacent.
bool cheap_valid(const Graph& g) {
    for(int i=0;i<g.n;++i)if(g.degree(i)>7)return false;
    for(int i=0;i<g.n;++i){
        uint32_t later=g.adj[i]&(~0u<<(i+1));
        while(later){int j=__builtin_ctz(later);later&=later-1;
            uint32_t common=g.adj[i]&g.adj[j];uint32_t thirds=common&(~0u<<(j+1));
            while(thirds){int k=__builtin_ctz(thirds);thirds&=thirds-1;if(__builtin_popcount(common&g.adj[k])>1)return false;}
        }
    }
    return true;
}

int obstruction(const Graph& g,const std::vector<Graph>& patterns){
    for(size_t i=0;i<patterns.size();++i)if(embeds(patterns[i],g))return int(i)+1;
    return 0;
}

int main(int argc,char**argv)try{
    int maxorder=18,time_limit=0;bool check=false;std::string obs="verification_v10/data/obstructions.json",output,summary;
    for(int i=1;i<argc;++i){std::string arg=argv[i];
        if(arg=="--check")check=true;
        else if(i+1<argc&&arg=="--max-order")maxorder=std::stoi(argv[++i]);
        else if(i+1<argc&&arg=="--time-limit")time_limit=std::stoi(argv[++i]);
        else if(i+1<argc&&arg=="--obstructions")obs=argv[++i];
        else if(i+1<argc&&arg=="--output")output=argv[++i];
        else if(i+1<argc&&arg=="--summary")summary=argv[++i];
        else throw std::runtime_error("unknown or missing argument: "+arg);
    }
    if(maxorder<4||maxorder>18)throw std::runtime_error("max-order must be4..18");
    nauty_check(WORDSIZE,1,18,NAUTYVERSIONID);
    auto patterns=load_obstructions(obs);
    if(check){std::string line;while(std::getline(std::cin,line)){auto g=decode(line);int which=cheap_valid(g)?obstruction(g,patterns):-1;std::cout<<(which==0)<<' '<<which<<'\n';}return 0;}
    std::ofstream outputfile;if(!output.empty()){outputfile.open(output);if(!outputfile)throw std::runtime_error("cannot write output");}
    std::ostream& out=output.empty()?std::cout:outputfile;
    std::vector<Graph> queue(1); // empty graph is a construction state, not a catalog record
    std::unordered_set<std::string> seen;
    uint64_t attempts=0,cheap_reject=0,duplicates=0,obstruction_reject=0;
    size_t processed=0;
    auto start=std::chrono::steady_clock::now();double elapsed=0;bool complete=true;
    while(processed<queue.size()){
        Graph base=queue[processed++]; // copy: appending children may move queue storage
        for(int old=0;old<=4;++old){
            if(old>base.n||base.n+4-old>maxorder)continue;
            std::array<int,4> chosen{};
            std::function<void(int,int)> select=[&](int depth,int first){
                if(depth<old){for(int v=first;v<=base.n-(old-depth);++v){chosen[depth]=v;select(depth+1,v+1);}return;}
                Graph child=base;child.n=base.n+4-old;for(int i=old;i<4;++i)chosen[i]=base.n+i-old;
                bool changed=false;
                for(int i=0;i<4;++i)for(int j=i+1;j<4;++j){if(!(child.adj[chosen[i]]&(1u<<chosen[j])))changed=true;child.edge(chosen[i],chosen[j]);}
                if(!changed)return;++attempts;
                if(!cheap_valid(child)){++cheap_reject;return;}
                std::string code=canonical(child);
                if(!seen.insert(code).second){++duplicates;return;}
                if(obstruction(child,patterns)){++obstruction_reject;return;}
                queue.push_back(child);out<<code<<'\n';
            };
            select(0,0);
        }
        elapsed=std::chrono::duration<double>(std::chrono::steady_clock::now()-start).count();
        if(processed%1000==0){std::cerr<<"processed="<<processed<<" accepted="<<queue.size()-1<<" attempts="<<attempts<<" unique_checked="<<seen.size()<<" seconds="<<elapsed<<'\n';out.flush();}
        if(time_limit&&elapsed>=time_limit){complete=false;break;}
    }
    std::array<uint64_t,19> count{};std::array<uint64_t,8> maxdeg{};
    for(size_t i=1;i<queue.size();++i){++count[queue[i].n];if(queue[i].n==maxorder){int d=0;for(int v=0;v<maxorder;++v)d=std::max(d,queue[i].degree(v));++maxdeg[d];}}
    std::ostringstream report;report<<"{\n  \"complete\": "<<(complete?"true":"false")<<",\n  \"max_order\": "<<maxorder<<",\n  \"accepted\": "<<queue.size()-1<<",\n  \"processed\": "<<processed<<",\n  \"frontier\": "<<queue.size()-processed<<",\n  \"attempts\": "<<attempts<<",\n  \"cheap_reject\": "<<cheap_reject<<",\n  \"isomorphic_duplicate\": "<<duplicates<<",\n  \"obstruction_reject\": "<<obstruction_reject<<",\n  \"elapsed_seconds\": "<<elapsed<<",\n  \"counts_by_order\": {";
    for(int n=4;n<=maxorder;++n)report<<(n==4?"":",")<<'\"'<<n<<"\":"<<count[n];
    report<<"},\n  \"max_order_counts_by_degree\": {";for(int d=0;d<=7;++d)report<<(d?",":"")<<'\"'<<d<<"\":"<<maxdeg[d];report<<"}\n}\n";
    std::cerr<<report.str();if(!summary.empty()){std::ofstream file(summary);if(!file)throw std::runtime_error("cannot write summary");file<<report.str();}
    return complete?0:2;
}catch(const std::exception& e){std::cerr<<e.what()<<'\n';return 1;}

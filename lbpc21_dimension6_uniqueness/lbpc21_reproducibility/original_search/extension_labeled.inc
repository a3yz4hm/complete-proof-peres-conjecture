struct Edge {
    int u,v;
};

std::vector<Mask> contexts(const Graph& g) {
    std::vector<Mask> result;
    auto search=[&](auto&& self, Mask clique, Mask free, int needed)->void {
        if(!needed) { result.push_back(clique); return; }
        while(std::popcount(free)>=needed) {
            int v=std::countr_zero(free);
            free^=vertex_bit(v);
            self(self,clique|vertex_bit(v),free&g[v],needed-1);
        }
    };
    search(search,0,all(g.size()),dimension);
    return result;
}

std::vector<Mask> assignments(const Graph& g,const std::vector<Mask>& bases) {
    std::vector<Mask> result;
    auto assign=[&](auto&& self,Mask ones,Mask available)->void {
        Mask choices=0;
        int width=dimension+1;
        for(Mask basis:bases) if(!(ones&basis)) {
            const Mask options=basis&available;
            const int count=std::popcount(options);
            if(!count)return;
            if(count<width){width=count;choices=options;}
        }
        if(!choices){result.push_back(ones);return;}
        for(;choices;choices&=choices-1) {
            const int v=std::countr_zero(choices);
            const Mask mark=vertex_bit(v);
            self(self,ones|mark,available&~(mark|g[v]));
        }
    };
    assign(assign,0,all(g.size()));
    return result;
}

bool admissible(Graph& g,const std::vector<Mask>& bases,int u,int v) {
    if(std::popcount(g[u])>=degree_limit||std::popcount(g[v])>=degree_limit)return false;
    for(Mask b:bases){
        if((b&vertex_bit(u)) && std::popcount(g[v]&b)>=4)return false;
        if((b&vertex_bit(v)) && std::popcount(g[u]&b)>=4)return false;
    }
    Mask common=g[u]&g[v];
    auto clique_exists=[&](auto&& self, Mask eligible, int needed)->bool {
        if(!needed)return true;
        while(std::popcount(eligible)>=needed) {
            const int w=std::countr_zero(eligible);
            eligible^=vertex_bit(w);
            if(self(self,eligible&g[w],needed-1))return true;
        }
        return false;
    };
    return !clique_exists(clique_exists,common,4);
}

void extend_all(const std::unordered_set<std::string>& roots,int n,int root_limit) {
    std::vector<std::string> ordered(roots.begin(),roots.end());
    std::sort(ordered.begin(),ordered.end());
    unsigned long long visited=0, duplicates=0, unblockable=0, uncolorable=0;
    int root_idx=0;
    for(const auto& code:ordered){
        if(root_limit>0&&root_idx>=root_limit)break;
        Graph g=decode(code,n);
        const auto bases=contexts(g);
        std::unordered_set<std::string> seen;
        unsigned long long last=visited;
        auto branch=[&](auto&& self,const std::vector<Mask>& colorings)->void {
            ++visited;
            if(!seen.insert(std::string(reinterpret_cast<const char*>(g.data()),g.size()*sizeof(Mask))).second){++duplicates;return;}
            if(colorings.empty()){
                ++uncolorable;
                std::cout<<"UNCOLOURABLE";
                for(Mask row:g) std::cout<<' '<<row;
                std::cout<<std::endl;
                return;
            }
            std::vector<Mask> allowed(n,0);
            for(int u=0;u<n;++u)
                for(int v=u+1;v<n;++v)
                    if(!(g[u]&vertex_bit(v))&&admissible(g,bases,u,v))allowed[u]|=vertex_bit(v);
            std::vector<Edge> best;
            int count=100;
            for(Mask stable:colorings) {
                int c=0;
                for(Mask m=stable;m;m&=m-1)c+=std::popcount(stable&allowed[std::countr_zero(m)]);
                if(!c){++unblockable;return;}
                if(c>=count)continue;
                count=c;
                best.clear();
                for(Mask m=stable;m;m&=m-1) {
                    const int u=std::countr_zero(m);
                    for(Mask ws=stable&allowed[u];ws;ws&=ws-1)best.push_back({u,std::countr_zero(ws)});
                }
            }
            for(auto [u,v]:best){
                Mask both=vertex_bit(u)|vertex_bit(v);
                std::vector<Mask> remaining;
                for(Mask f:colorings)if((f&both)!=both)remaining.push_back(f);
                g[u]|=vertex_bit(v);g[v]|=vertex_bit(u);
                self(self,remaining);
                g[u]^=vertex_bit(v);g[v]^=vertex_bit(u);
            }
        };
        const auto initial=assignments(g,bases);
        branch(branch,initial);
        ++root_idx;
        std::cerr<<"root "<<root_idx<<" bases "<<bases.size()<<" assignments "<<initial.size()
                 <<" calls "<<visited-last<<" cumulative "<<visited<<" uncolorable "<<uncolorable<<'\n';
    }
    std::cerr<<"Extension totals "<<root_idx<<" "<<visited<<" "<<duplicates<<" "<<unblockable<<" "<<uncolorable<<'\n';
}

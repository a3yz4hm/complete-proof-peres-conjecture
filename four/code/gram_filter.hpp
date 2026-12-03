// Exact, conservative screening of ten-event GHZ Gram systems.
// Overflow never rejects: it returns Overflow and must be retained by callers.
#ifndef KS_V10_GRAM_FILTER_HPP
#define KS_V10_GRAM_FILTER_HPP
#include <algorithm>
#include <array>
#include <cstdint>
#include <functional>
#include <limits>
#include <stdexcept>
#include <vector>

namespace gram_filter {
using Int = std::int64_t;
using Wide = __int128_t;
using Row = std::vector<Int>;
using Matrix = std::vector<Row>;
constexpr Int LIMIT = Int(1) << 60;
enum class Status { RejectZero, RejectCollinear, RejectInconsistent, RejectNonPSD, Pass, Overflow };
struct Result { Status status; int dimension; int gram_rank = -1; int free_parameters = -1; };
inline const char* status_name(Status s) {
    switch(s) {
        case Status::RejectZero: return "zero";
        case Status::RejectCollinear: return "collinear";
        case Status::RejectInconsistent: return "inconsistent";
        case Status::RejectNonPSD: return "nonpsd";
        case Status::Overflow: return "overflow";
        default: return "pass";
    }
}
struct ArithmeticOverflow {};
inline Wide gcd(Wide a, Wide b) {
    if (a < 0) a = -a;
    if (b < 0) b = -b;
    while (b) { Wide r = a % b; a = b; b = r; }
    return a;
}
inline Row primitive(const std::vector<Wide>& values, bool orient=true) {
    Wide divisor = 0;
    int sign = 1;
    bool first = true;
    for (Wide x : values) {
        divisor = gcd(divisor, x);
        if (x && first) { sign = x < 0 ? -1 : 1; first = false; }
    }
    Row row(values.size(), 0);
    if (!divisor) return row;
    for (size_t i = 0; i < values.size(); ++i) {
        Wide x = values[i] / divisor * (orient ? sign : 1);
        if (x <= -LIMIT || x >= LIMIT) throw ArithmeticOverflow{};
        row[i] = static_cast<Int>(x);
    }
    return row;
}
inline Row eliminate(const Row& a, const Row& pivot, size_t column, bool orient=true) {
    if (!a[column]) return a;
    Int divisor = static_cast<Int>(gcd(a[column], pivot[column]));
    Int u = pivot[column] / divisor, v = a[column] / divisor;
    std::vector<Wide> result(a.size());
    for (size_t j = 0; j < a.size(); ++j)
        result[j] = Wide(u) * a[j] - Wide(v) * pivot[j];
    return primitive(result,orient);
}
inline std::vector<int> rref(Matrix& rows, int columns) {
    std::vector<int> pivots;
    size_t rank = 0;
    for (int column = 0; column < columns && rank < rows.size(); ++column) {
        size_t selected = rank;
        while (selected < rows.size() && !rows[selected][column]) ++selected;
        if (selected == rows.size()) continue;
        std::swap(rows[rank], rows[selected]);
        for (size_t i = 0; i < rows.size(); ++i)
            if (i != rank && rows[i][column]) rows[i] = eliminate(rows[i], rows[rank], column);
        pivots.push_back(column);
        ++rank;
    }
    rows.resize(rank);
    return pivots;
}

constexpr Int PRIME = 1000000007;
inline Int mod(Int x) { x %= PRIME; return x < 0 ? x + PRIME : x; }
inline Int power(Int a, Int b) {
    Int r=1;
    for(;b;b>>=1,a=a*a%PRIME) if(b&1) r=r*a%PRIME;
    return r;
}
inline bool modular_full_augmented_rank(Matrix rows, int variables) {
    // This ONE-SIDED test is sound: rank_Q([M|b]) >= rank_Fp([M|b]).
    // Only rank_Fp([M|b])=variables+1 proves inconsistency over Q.
    // A rank-deficient mod-p inconsistency by itself is NEVER used to reject.
    for(auto& row:rows) for(Int& value:row) value=mod(value);
    int rank=0;
    for(int col=0;col<=variables && rank<int(rows.size());++col) {
        int selected=rank;
        while(selected<int(rows.size()) && !rows[selected][col]) ++selected;
        if(selected==int(rows.size())) continue;
        std::swap(rows[rank],rows[selected]);
        Int inverse=power(rows[rank][col],PRIME-2);
        for(int j=col;j<=variables;++j) rows[rank][j]=rows[rank][j]*inverse%PRIME;
        for(int i=rank+1;i<int(rows.size());++i) if(rows[i][col]) {
            Int scalar=rows[i][col];
            for(int j=col;j<=variables;++j)
                rows[i][j]=mod(rows[i][j]-scalar*rows[rank][j]%PRIME);
        }
        ++rank;
    }
    return rank==variables+1;
}

inline bool modular_gram_inconsistent(const std::array<unsigned,10>& adjacency,
                                     const Matrix& numerators, const Row& denominators,
                                     int dimension) {
    int variables=dimension*(dimension+1)/2;
    auto bilinear=[&](int a,int b) {
        Row coefficients(variables+1,0);
        int k=0;
        for(int i=0;i<dimension;++i) for(int j=i;j<dimension;++j,++k) {
            coefficients[k]=mod(numerators[a][i])*mod(numerators[b][j])%PRIME;
            if(i!=j) coefficients[k]=(coefficients[k]+mod(numerators[a][j])*mod(numerators[b][i]))%PRIME;
        }
        return coefficients;
    };
    Matrix rows;
    Row norm=bilinear(10,10);
    norm[variables]=mod(denominators[10])*mod(denominators[10])%PRIME;
    rows.push_back(norm);
    for(int i=0;i<10;++i) {
        Row projection=bilinear(i,10), diagonal=bilinear(i,i);
        for(int k=0;k<variables;++k)
            projection[k]=mod(projection[k]*mod(denominators[i])%PRIME
                              -diagonal[k]*mod(denominators[10])%PRIME);
        rows.push_back(projection);
    }
    for(int i=0;i<10;++i) for(int j=i+1;j<10;++j)
        if(adjacency[i]&(1u<<j)) rows.push_back(bilinear(i,j));
    return modular_full_augmented_rank(rows,variables);
}

inline Int checked(Wide x) {
    if(x <= -LIMIT || x >= LIMIT) throw ArithmeticOverflow{};
    return static_cast<Int>(x);
}
inline Matrix exact_gram_rows(const std::array<unsigned,10>& adjacency,
                             const Matrix& t,const Row& d,int dimension) {
    // Triple products below fit in Wide, with generous room for sums.
    for(const auto& row:t) for(Int x:row)
        if(x <= -(Int(1)<<18) || x >= (Int(1)<<18)) throw ArithmeticOverflow{};
    for(Int x:d) if(x <= -(Int(1)<<18) || x >= (Int(1)<<18)) throw ArithmeticOverflow{};
    int variables=dimension*(dimension+1)/2;
    auto bilinear=[&](int a,int b) {
        std::vector<Wide> row(variables+1,0);
        int k=0;
        for(int i=0;i<dimension;++i) for(int j=i;j<dimension;++j,++k) {
            row[k]=Wide(t[a][i])*t[b][j];
            if(i!=j) row[k]+=Wide(t[a][j])*t[b][i];
        }
        return row;
    };
    Matrix rows;
    auto norm=bilinear(10,10);
    norm[variables]=Wide(d[10])*d[10];
    rows.push_back(primitive(norm));
    for(int i=0;i<10;++i) {
        auto projection=bilinear(i,10),diagonal=bilinear(i,i);
        for(int k=0;k<variables;++k) projection[k]=projection[k]*d[i]-diagonal[k]*d[10];
        rows.push_back(primitive(projection));
    }
    for(int i=0;i<10;++i) for(int j=i+1;j<10;++j)
        if(adjacency[i]&(1u<<j)) rows.push_back(primitive(bilinear(i,j)));
    return rows;
}

inline std::vector<int> incremental_echelon(Matrix& equations,int variables) {
    Matrix basis(variables+1);
    for(Row row:equations) {
        for(int column=0;column<=variables;++column) if(row[column]) {
            if(basis[column].empty()) { basis[column]=row; break; }
            row=eliminate(row,basis[column],column);
        }
        if(!basis[variables].empty()) {
            equations={basis[variables]};
            return {variables};
        }
    }
    equations.clear();
    std::vector<int> pivots;
    for(int column=0;column<variables;++column) if(!basis[column].empty()) {
        pivots.push_back(column);
        equations.push_back(basis[column]);
    }
    return pivots;
}

inline int integer_psd_rank(Matrix K) {
    // Each Schur complement is multiplied by a strictly positive pivot.
    // Common positive gcd normalization preserves every sign and PSD status.
    int rank=0;
    while(!K.empty()) {
        int n=static_cast<int>(K.size()),pivot=-1;
        for(int i=0;i<n;++i) {
            if(K[i][i]<0) return -1;
            if(!K[i][i]) {
                for(Int x:K[i]) if(x) return -1;
            } else if(pivot<0) pivot=i;
        }
        if(pivot<0) return rank;
        std::vector<int> rest;
        for(int i=0;i<n;++i) if(i!=pivot) rest.push_back(i);
        std::vector<Wide> flat;
        for(int i:rest) for(int j:rest)
            flat.push_back(Wide(K[pivot][pivot])*K[i][j]-Wide(K[i][pivot])*K[pivot][j]);
        auto normalized=primitive(flat,false);
        K=Matrix(n-1,Row(n-1));
        int k=0;
        for(auto& row:K) for(Int& x:row) x=normalized[k++];
        ++rank;
    }
    return rank;
}

inline int fixed_quadratic_sign(const Row& vector,const Matrix& equations,
                               const std::vector<int>& pivots) {
    int dimension=static_cast<int>(vector.size()),variables=dimension*(dimension+1)/2;
    std::vector<Wide> raw(variables+1,0);
    int k=0;
    for(int i=0;i<dimension;++i) for(int j=i;j<dimension;++j,++k)
        raw[k]=Wide(vector[i])*vector[j]*(i==j?1:2);
    Row row=primitive(raw,false);
    for(size_t i=0;i<pivots.size();++i) if(row[pivots[i]])
        row=eliminate(row,equations[i],pivots[i],false);
    for(int i=0;i<variables;++i) if(row[i]) return 2; // parameter-dependent
    return row[variables]>0 ? -1 : row[variables]<0 ? 1 : 0;
}

inline bool parameter_negative(const Matrix& equations,const std::vector<int>& pivots,
                               const Matrix& t,const Row& d,int dimension) {
    for(int i=0;i<dimension;++i) {
        Row vector(dimension,0); vector[i]=1;
        if(fixed_quadratic_sign(vector,equations,pivots)<0) return true;
    }
    // Search vectors formed by <=3 original y_i/h coordinates with coefficients
    // +/-1. Clearing their denominators only scales quadratic values positively.
    auto test=[&](int i,int j,int k,int sj,int sk) {
        Int denominator=1;
        for(int a:{i,j,k}) if(a>=0)
            denominator=checked(Wide(denominator/gcd(denominator,d[a]))*d[a]);
        Row vector(dimension,0);
        for(int x=0;x<dimension;++x) {
            Wide sum=Wide(t[i][x])*(denominator/d[i]);
            if(j>=0) sum+=Wide(sj)*t[j][x]*(denominator/d[j]);
            if(k>=0) sum+=Wide(sk)*t[k][x]*(denominator/d[k]);
            vector[x]=checked(sum);
        }
        return fixed_quadratic_sign(vector,equations,pivots)<0;
    };
    for(int i=0;i<11;++i) if(test(i,-1,-1,1,1)) return true;
    for(int i=0;i<11;++i) for(int j=i+1;j<11;++j)
        for(int sj:{-1,1}) if(test(i,j,-1,sj,1)) return true;
    for(int i=0;i<11;++i) for(int j=i+1;j<11;++j) for(int k=j+1;k<11;++k)
        for(int sj:{-1,1}) for(int sk:{-1,1}) if(test(i,j,k,sj,sk)) return true;
    return false;
}

inline std::vector<Matrix> affine_matrices(const Matrix& equations,
                                          const std::vector<int>& pivots,int dimension) {
    int variables=dimension*(dimension+1)/2;
    std::vector<int> free_columns;
    for(int i=0;i<variables;++i)
        if(std::find(pivots.begin(),pivots.end(),i)==pivots.end()) free_columns.push_back(i);
    Int denominator=1;
    for(size_t i=0;i<pivots.size();++i)
        denominator=checked(Wide(denominator/gcd(denominator,equations[i][pivots[i]]))*equations[i][pivots[i]]);
    Matrix values(free_columns.size()+1,Row(variables,0));
    for(size_t i=0;i<pivots.size();++i) {
        Int scale=denominator/equations[i][pivots[i]];
        values[0][pivots[i]]=checked(Wide(scale)*equations[i][variables]);
        for(size_t j=0;j<free_columns.size();++j)
            values[j+1][pivots[i]]=checked(-Wide(scale)*equations[i][free_columns[j]]);
    }
    for(size_t j=0;j<free_columns.size();++j) values[j+1][free_columns[j]]=denominator;
    std::vector<Matrix> matrices(values.size(),Matrix(dimension,Row(dimension)));
    for(size_t a=0;a<values.size();++a) {
        int k=0;
        for(int i=0;i<dimension;++i) for(int j=i;j<dimension;++j,++k)
            matrices[a][i][j]=matrices[a][j][i]=values[a][k];
    }
    return matrices;
}

inline Wide quadratic(const Matrix& K,const Row& q) {
    for(Int x:q) if(x <= -(Int(1)<<18) || x >= (Int(1)<<18)) throw ArithmeticOverflow{};
    Wide value=0;
    for(size_t i=0;i<q.size();++i) if(q[i]) {
        value+=Wide(K[i][i])*q[i]*q[i];
        for(size_t j=i+1;j<q.size();++j) if(q[j]) value+=Wide(2)*K[i][j]*q[i]*q[j];
    }
    return value;
}
inline int affine_quadratic_sign(const std::vector<Matrix>& matrices,const Row& q) {
    Wide value=quadratic(matrices[0],q);
    for(size_t i=1;i<matrices.size();++i) if(quadratic(matrices[i],q)) return 2;
    return value<0 ? -1 : value>0 ? 1 : 0;
}
inline bool bounded_negative(const std::vector<Matrix>& matrices,int dimension,int bound) {
    Row vector(dimension,0);
    std::function<bool(int,bool)> search=[&](int index,bool started) {
        if(index==dimension) {
            if(!started || quadratic(matrices[0],vector)>=0) return false;
            for(size_t i=1;i<matrices.size();++i) if(quadratic(matrices[i],vector)) return false;
            return true;
        }
        for(int value=0;value<=bound;++value) {
            vector[index]=value;
            if(search(index+1,started || value)) return true;
            if(value && started) {
                vector[index]=-value;
                if(search(index+1,true)) return true;
            }
        }
        return false;
    };
    return search(0,false);
}

inline Status parameter_screen(const std::vector<Matrix>& matrices,const Matrix& equations,
                               const std::vector<int>& pivots,const Matrix& t,const Row& d,int dimension) {
    for(int i=0;i<10;++i) {
        int sign=affine_quadratic_sign(matrices,t[i]);
        if(sign==0) return Status::RejectZero;
        if(sign<0) return Status::RejectNonPSD;
    }
    for(int i=0;i<10;++i) for(int j=i+1;j<10;++j) {
        Row difference(dimension);
        for(int k=0;k<dimension;++k)
            difference[k]=checked(Wide(t[i][k])*d[j]-Wide(t[j][k])*d[i]);
        int sign=affine_quadratic_sign(matrices,difference);
        if(sign==0) return Status::RejectCollinear;
        if(sign<0) return Status::RejectNonPSD;
    }
    if(dimension<=7 && bounded_negative(matrices,dimension,2)) return Status::RejectNonPSD;
    if(parameter_negative(equations,pivots,t,d,dimension)) return Status::RejectNonPSD;
    return Status::Pass;
}

inline Result exact_gram_screen(const std::array<unsigned,10>& adjacency,
                               const Matrix& t,const Row& d,int dimension) {
    int variables=dimension*(dimension+1)/2;
    Matrix equations=exact_gram_rows(adjacency,t,d,dimension);
    auto pivots=incremental_echelon(equations,variables);
    if(!pivots.empty() && pivots.back()==variables)
        return {Status::RejectInconsistent,dimension};
    int free=variables-static_cast<int>(pivots.size());
    // Back-substitute to RREF-style equations with positive integer pivots.
    for(int i=static_cast<int>(pivots.size())-1;i>=0;--i) for(int j=0;j<i;++j)
        if(equations[j][pivots[i]]) equations[j]=eliminate(equations[j],equations[i],pivots[i]);
    auto matrices=affine_matrices(equations,pivots,dimension);
    if(free) {
        auto status=parameter_screen(matrices,equations,pivots,t,d,dimension);
        return {status,dimension,-1,free};
    }
    Matrix K=matrices[0];
    int rank=integer_psd_rank(K);
    if(rank<0) return {Status::RejectNonPSD,dimension,-1,0};
    // Strict event positivity and ray injectivity in the unique PSD solution.
    Matrix inner(10,Row(10));
    for(int i=0;i<10;++i) {
        Row product(dimension);
        for(int a=0;a<dimension;++a) {
            Wide value=0;
            for(int b=0;b<dimension;++b) value+=Wide(K[a][b])*t[i][b];
            product[a]=checked(value);
        }
        for(int j=0;j<10;++j) {
            Wide value=0;
            for(int a=0;a<dimension;++a) value+=Wide(t[j][a])*product[a];
            inner[i][j]=checked(value);
        }
        if(inner[i][i]<=0) return {Status::RejectZero,dimension,rank,0};
    }
    for(int i=0;i<10;++i) for(int j=i+1;j<10;++j)
        if(Wide(inner[i][i])*inner[j][j]-Wide(inner[i][j])*inner[i][j]<=0)
            return {Status::RejectCollinear,dimension,rank,0};
    return {Status::Pass,dimension,rank,0};
}

inline Result screen(const std::array<unsigned,10>& adjacency,
                     const std::vector<unsigned>& contexts, bool check_affine=true) {
    int dimension = -1;
    try {
        Matrix relations;
        for (unsigned c : contexts) {
            if (c & ~1023u) throw std::invalid_argument("context outside vertices 0,...,9");
            Row row(11, 0);
            for(int i=0;i<10;++i) row[i] = bool(c & (1u << i));
            row[10] = -1;
            relations.push_back(row);
        }
        auto pivots = rref(relations, 11);
        dimension = 11 - static_cast<int>(pivots.size());
        std::vector<int> free_columns;
        for (int i=0;i<11;++i)
            if(std::find(pivots.begin(),pivots.end(),i)==pivots.end()) free_columns.push_back(i);
        // Each row is the coordinate vector of y_i (or h) in a free vector basis,
        // up to its own nonzero rational denominator. Primitive representatives
        // suffice for forced-zero and forced-collinearity tests.
        Matrix coordinates(11, Row(dimension,0));
        Matrix numerators(11, Row(dimension,0));
        Row denominators(11,1);
        for (int j=0;j<dimension;++j) coordinates[free_columns[j]][j]=1;
        for (int j=0;j<dimension;++j) numerators[free_columns[j]][j]=1;
        for (size_t i=0;i<pivots.size();++i) {
            std::vector<Wide> row(dimension);
            for(int j=0;j<dimension;++j) row[j]=-Wide(relations[i][free_columns[j]]);
            coordinates[pivots[i]]=primitive(row);
            for(int j=0;j<dimension;++j) numerators[pivots[i]][j]=static_cast<Int>(row[j]);
            denominators[pivots[i]]=relations[i][pivots[i]];
        }
        for (const auto& row:coordinates)
            if(std::all_of(row.begin(),row.end(),[](Int x){return x==0;}))
                return {Status::RejectZero,dimension};
        for(int i=0;i<10;++i) for(int j=i+1;j<10;++j)
            if(coordinates[i]==coordinates[j]) return {Status::RejectCollinear,dimension};
        if(check_affine && modular_gram_inconsistent(adjacency,numerators,denominators,dimension))
            return {Status::RejectInconsistent,dimension};
        if(check_affine) return exact_gram_screen(adjacency,numerators,denominators,dimension);
        return {Status::Pass,dimension};
    } catch (const ArithmeticOverflow&) {
        return {Status::Overflow,dimension};
    }
}
} // namespace gram_filter
#endif

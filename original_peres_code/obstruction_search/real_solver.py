"""枚举实数 d 维的极小 injective 正交表示障碍。

用法示例
--------
    python enumerate_real_obstructions.py 8 4 7

三个位置参数依次是：
    n   枚举图的顶点数；
    d   被检验的实向量空间维数；
    dd  所枚举图的最大度上界。

程序只要求“边 => 正交”，非边仍然允许正交；不同顶点必须对应不同
的一维子空间。nauty/geng 负责无同构图枚举，Z3/NLSAT 负责精确的
实闭域判定。数据库和本次新结果均采用 headerless graph6 格式。
"""

from __future__ import annotations

import argparse
import multiprocessing
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from itertools import combinations
from pathlib import Path


ROOT = Path(__file__).resolve().parent
LOCAL_DEPS = ROOT / ".deps"
if LOCAL_DEPS.is_dir():  # 允许把 z3-solver 安装在项目内，避免修改系统 Python。
    sys.path.insert(0, str(LOCAL_DEPS))

try:
    import z3
except ImportError as error:
    raise SystemExit(
        "缺少 z3-solver。请执行：python -m pip install z3-solver"
    ) from error


RESULTS = ROOT / "results"


def default_nauty_tool(name: str) -> Path:
    """Find a package-local or PATH-installed nauty tool."""

    local = ROOT / "nauty" / f"{name}.exe"
    if local.is_file():
        return local
    located = shutil.which(name) or shutil.which(f"{name}.exe")
    if located:
        return Path(located)
    return local


DEFAULT_GENG = default_nauty_tool("geng")
DEFAULT_LABELG = default_nauty_tool("labelg")
Graph = tuple[int, ...]  # graph[v] 是顶点 v 的邻接点位掩码。


# ---------------------------------------------------------------------------
# graph6 与基本图操作
# ---------------------------------------------------------------------------

def decode_graph6(code: str) -> Graph:
    """读取至多 62 个顶点的 headerless graph6 编码。"""
    code = code.strip()
    if not code or code.startswith(">>"):
        raise ValueError("需要一条不带 graph6 文件头的编码。")
    n = ord(code[0]) - 63
    if not 0 <= n <= 62:
        raise ValueError("当前精简实现只支持 n <= 62。")

    bits = [
        (ord(char) - 63 >> shift) & 1
        for char in code[1:]
        for shift in range(5, -1, -1)
    ]
    graph = [0] * n
    index = 0
    for upper in range(1, n):
        for lower in range(upper):
            if bits[index]:
                graph[lower] |= 1 << upper
                graph[upper] |= 1 << lower
            index += 1
    return tuple(graph)


def encode_graph6(graph: Graph) -> str:
    """把图编码为 headerless graph6；用于保存删边所得的新核。"""
    n = len(graph)
    if n > 62:
        raise ValueError("当前精简实现只支持 n <= 62。")
    bits = [
        (graph[lower] >> upper) & 1
        for upper in range(1, n)
        for lower in range(upper)
    ]
    bits.extend([0] * (-len(bits) % 6))
    body = "".join(
        chr(63 + sum(bits[i + j] << (5 - j) for j in range(6)))
        for i in range(0, len(bits), 6)
    )
    return chr(63 + n) + body


def edges(graph: Graph) -> list[tuple[int, int]]:
    return [
        (u, v)
        for u in range(len(graph))
        for v in range(u + 1, len(graph))
        if graph[u] >> v & 1
    ]


def delete_edge(graph: Graph, edge: tuple[int, int]) -> Graph:
    u, v = edge
    result = list(graph)
    result[u] &= ~(1 << v)
    result[v] &= ~(1 << u)
    return tuple(result)


def remove_isolated_vertices(graph: Graph) -> Graph:
    """极小障碍没有孤立点；删去它们并把剩余顶点重新编号。"""
    kept = [v for v, neighbors in enumerate(graph) if neighbors]
    position = {old: new for new, old in enumerate(kept)}
    return tuple(
        sum(1 << position[v] for v in kept if graph[u] >> v & 1)
        for u in kept
    )


def is_connected(graph: Graph) -> bool:
    """空图不连通；单顶点图连通。"""
    if not graph:
        return False
    reached, frontier = 0, 1
    while frontier:
        reached |= frontier
        neighbors = 0
        bits = frontier
        while bits:
            bit = bits & -bits
            neighbors |= graph[bit.bit_length() - 1]
            bits ^= bit
        frontier = neighbors & ~reached
    return reached.bit_count() == len(graph)


def find_clique(graph: Graph, size: int) -> tuple[int, ...] | None:
    """用位集回溯寻找一个给定大小的团。"""
    all_vertices = (1 << len(graph)) - 1

    def search(candidates: int, chosen: tuple[int, ...]) -> tuple[int, ...] | None:
        needed = size - len(chosen)
        if needed == 0:
            return chosen
        while candidates.bit_count() >= needed:
            bit = candidates & -candidates
            vertex = bit.bit_length() - 1
            candidates ^= bit
            answer = search(candidates & graph[vertex], chosen + (vertex,))
            if answer is not None:
                return answer
        return None

    return search(all_vertices, ())


def largest_clique_at_most_d(graph: Graph, d: int) -> tuple[int, ...]:
    """已知图不含 K_(d+1) 后，找一个最大团用于固定坐标系。"""
    for size in range(min(d, len(graph)), 0, -1):
        clique = find_clique(graph, size)
        if clique is not None:
            return clique
    return ()


# ---------------------------------------------------------------------------
# 普通子图包含（不是诱导子图）
# ---------------------------------------------------------------------------

def contains_subgraph(host: Graph, pattern: Graph) -> bool:
    """判断 host 是否含有一个与 pattern 同构的普通子图。

    这里只要求 pattern 的边映到 host 的边；host 中多出的边没有影响。
    顶点按“度数、邻居度数和”降序安排，以尽早剪枝。
    """
    if len(pattern) > len(host) or len(edges(pattern)) > len(edges(host)):
        return False

    host_degrees = [row.bit_count() for row in host]
    pattern_degrees = [row.bit_count() for row in pattern]
    order = sorted(
        range(len(pattern)),
        key=lambda u: (
            pattern_degrees[u],
            sum(pattern_degrees[v] for v in range(len(pattern)) if pattern[u] >> v & 1),
        ),
        reverse=True,
    )
    candidates = [
        [v for v, degree in enumerate(host_degrees) if degree >= pattern_degrees[u]]
        for u in range(len(pattern))
    ]
    image = [-1] * len(pattern)

    def search(level: int, used: int) -> bool:
        if level == len(order):
            return True
        u = order[level]
        for v in candidates[u]:
            if used >> v & 1:
                continue
            if all(
                not (pattern[u] >> old_u & 1) or (host[v] >> image[old_u] & 1)
                for old_u in order[:level]
            ):
                image[u] = v
                if search(level + 1, used | 1 << v):
                    return True
                image[u] = -1
        return False

    return search(0, 0)


# ---------------------------------------------------------------------------
# 精确实代数判定
# ---------------------------------------------------------------------------

class RealOrthogonalOracle:
    """把图翻译成 QF_NRA，并用 Z3/NLSAT 精确判定。

    返回值只有 "sat"、"unsat"、"unknown"。unknown（通常由用户设置的
    超时产生）绝不作为障碍记录。
    """

    def __init__(self, dimension: int, timeout_seconds: float = 0):
        self.d = dimension
        self.timeout_ms = round(1000 * timeout_seconds)
        self.cache: dict[Graph, str] = {}
        self.calls = 0

    def check(self, graph: Graph) -> str:
        if graph in self.cache:
            return self.cache[graph]

        self.calls += 1
        solver = z3.SolverFor("QF_NRA")
        if self.timeout_ms:
            solver.set(timeout=self.timeout_ms)

        x = [
            [z3.Real(f"x_{vertex}_{coordinate}") for coordinate in range(self.d)]
            for vertex in range(len(graph))
        ]

        # 单位长度排除零向量，也使“不共线”等价于内积平方严格小于 1。
        for vector in x:
            solver.add(sum(entry * entry for entry in vector) == 1)

        for u, v in combinations(range(len(graph)), 2):
            product = sum(x[u][k] * x[v][k] for k in range(self.d))
            if graph[u] >> v & 1:
                solver.add(product == 0)       # 图的边必须表示为正交。
            else:
                solver.add(product * product < 1)  # 不同顶点不能是同一条射线。

        # 任意正交表示均可整体作正交变换，把一个团送到前几个标准基向量。
        # 这是等价的规范固定，能显著减小 NLSAT 的搜索空间。
        for axis, vertex in enumerate(largest_clique_at_most_d(graph, self.d)):
            for coordinate in range(self.d):
                solver.add(x[vertex][coordinate] == int(axis == coordinate))

        answer = solver.check()
        status = str(answer)
        if status not in {"sat", "unsat"}:
            status = "unknown"
        self.cache[graph] = status
        return status


# ---------------------------------------------------------------------------
# nauty 枚举、规范化与数据库
# ---------------------------------------------------------------------------

def canonical_code(graph: Graph, labelg: Path) -> str:
    """调用 nauty/labelg 得到同构类的规范 graph6 编码。"""
    completed = subprocess.run(
        [str(labelg), "-q"],
        input=encode_graph6(graph) + "\n",
        text=True,
        capture_output=True,
        check=True,
    )
    return next(line.strip() for line in completed.stdout.splitlines() if line.strip())


def generate_graphs(geng: Path, n: int, max_degree: int):
    """按边数递增生成全部满足最大度上界的无同构 n 顶点图。"""
    max_edges = min(n * (n - 1) // 2, n * max_degree // 2)

    for edge_count in range(max_edges + 1):
        command = [
            str(geng),
            "-q",
            f"-D{max_degree}",
            str(n),
            f"{edge_count}:{edge_count}",
        ]
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            text=True,
            encoding="ascii",
        )
        assert process.stdout is not None
        for line in process.stdout:
            code = line.strip()
            if code:
                yield code, decode_graph6(code)
        if process.wait() != 0:
            raise RuntimeError(f"geng 执行失败：{' '.join(command)}")


def load_database(path: Path) -> dict[str, Graph]:
    if not path.exists():
        return {}
    result = {}
    for line in path.read_text(encoding="ascii").splitlines():
        code = line.strip()
        if code and not code.startswith("#") and code != ">>graph6<<":
            result[code] = decode_graph6(code)
    return result


def read_graph_file(path: Path, order: int):
    """读取 graph6 候选文件；用于只给未决图增加时限后重新求解。"""
    for line in path.read_text(encoding="ascii").splitlines():
        code = line.strip()
        if not code or code.startswith("#") or code == ">>graph6<<":
            continue
        graph = decode_graph6(code)
        if len(graph) != order:
            raise ValueError(f"{code} 的顶点数不是指定的 n={order}。")
        yield code, graph


def save_codes(path: Path, codes: dict[str, Graph] | set[str]) -> None:
    """排序并原子式覆盖文本库，避免中途中断留下半行数据。"""
    if isinstance(codes, dict):
        ordered = sorted(codes, key=lambda code: (len(codes[code]), len(edges(codes[code])), code))
    else:
        ordered = sorted(codes)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        "".join(code + "\n" for code in ordered), encoding="ascii", newline="\n"
    )
    temporary.replace(path)


def minimize_unsat(graph: Graph, oracle: RealOrthogonalOracle) -> Graph | None:
    """逐边收缩无解图；遇到 unknown 就保守放弃，不生成未经证明的核。"""
    core = graph
    for edge in edges(graph):
        if not (core[edge[0]] >> edge[1] & 1):
            continue
        status = oracle.check(delete_edge(core, edge))
        if status == "unknown":
            return None
        if status == "unsat":
            core = delete_edge(core, edge)

    core = remove_isolated_vertices(core)
    return core if core and oracle.check(core) == "unsat" else None


# 每个子进程保留一个求解器包装器，使同一进程内的删边结果可以复用。
_WORKER_ORACLE: RealOrthogonalOracle | None = None
_WORKER_LABELG: Path | None = None


def initialize_worker(dimension: int, timeout: float, labelg: str) -> None:
    global _WORKER_ORACLE, _WORKER_LABELG
    _WORKER_ORACLE = RealOrthogonalOracle(dimension, timeout)
    _WORKER_LABELG = Path(labelg)


def analyze_graph(code: str, graph: Graph) -> tuple[str, str, str, Graph, int, bool]:
    """子进程任务：判定一张图；无解时继续提取并规范化极小核。"""
    assert _WORKER_ORACLE is not None and _WORKER_LABELG is not None
    before = _WORKER_ORACLE.calls
    status = _WORKER_ORACLE.check(graph)
    initially_unsat = status == "unsat"
    core: Graph = ()
    core_code = ""

    if initially_unsat:
        minimized = minimize_unsat(graph, _WORKER_ORACLE)
        if minimized is None:          # 删边判定中若超时，不能声称已经证明极小。
            status = "unknown"
        else:
            core = minimized
            core_code = canonical_code(core, _WORKER_LABELG)

    calls = _WORKER_ORACLE.calls - before
    return code, status, core_code, core, calls, initially_unsat


def worker_analyze(item: tuple[str, Graph]):
    return analyze_graph(*item)


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="枚举实数 d 维 injective 正交表示的极小违背图。"
    )
    parser.add_argument("n", type=int, help="需要枚举的顶点数")
    parser.add_argument("d", type=int, help="需要违背的实空间维数")
    parser.add_argument("dd", type=int, help="最大度数上界")
    parser.add_argument("--db", type=Path, help="累积的极小障碍 graph6 数据库")
    parser.add_argument("--output", type=Path, help="本次发现的新极小障碍")
    parser.add_argument("--unknown", type=Path, help="求解器未能判定的候选图")
    parser.add_argument("--input", type=Path, help="只处理指定的 graph6 候选文件")
    parser.add_argument("--geng", type=Path, default=DEFAULT_GENG)
    parser.add_argument("--labelg", type=Path, default=DEFAULT_LABELG)
    parser.add_argument(
        "--timeout",
        type=float,
        default=60,
        help="每次代数判定的秒数上限，默认 60；0 表示不设上限",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=min(8, max(1, (os.cpu_count() or 2) - 1)),
        help="并行求解进程数；默认自动选择且最多为 8",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=0,
        help="每批送入求解器的图数；0 表示 workers 的两倍",
    )
    parser.add_argument(
        "--progress",
        type=int,
        default=100,
        help="每处理多少张图显示一次进度；0 表示关闭",
    )
    args = parser.parse_args()

    if args.d < 2:
        parser.error("当前程序使用的连通性剪枝要求 d >= 2。")
    if not 1 <= args.n <= 62 or not 0 <= args.dd < args.n:
        parser.error("需要 1 <= n <= 62 且 0 <= dd < n。")
    if args.workers < 1 or args.batch_size < 0 or args.timeout < 0:
        parser.error("需要 workers >= 1、batch-size >= 0、timeout >= 0。")
    if not args.geng.is_file() or not args.labelg.is_file():
        parser.error("没有找到 nauty 的 geng.exe 或 labelg.exe。")
    if args.input and not args.input.is_file():
        parser.error(f"没有找到候选文件：{args.input}")

    database_path = args.db or RESULTS / f"obstructions_d{args.d}.g6"
    output_path = args.output or RESULTS / (
        f"minimal_real_obstructions_n{args.n}_d{args.d}_D{args.dd}.g6"
    )
    unknown_path = args.unknown or RESULTS / (
        f"unknown_n{args.n}_d{args.d}_D{args.dd}.g6"
    )
    # 若直接重跑默认 unknown 文件，枚举完成前不能用检查点覆盖输入源。
    checkpoint_unknown = not args.input or args.input.resolve() != unknown_path.resolve()

    library = load_database(database_path)
    new_codes: dict[str, Graph] = {}
    unknown_codes: set[str] = set()
    counts = {
        "enumerated": 0,
        "trivial_clique": 0,
        "structural": 0,
        "known_core": 0,
        "sat": 0,
        "unsat_candidates": 0,
        "new_cores": 0,
        "unknown": 0,
        "solver_calls": 0,
    }
    started = time.perf_counter()
    batch_size = args.batch_size or 2 * args.workers
    source = (
        read_graph_file(args.input, args.n)
        if args.input
        else generate_graphs(args.geng, args.n, args.dd)
    )

    print(
        f"START workers={args.workers} batch={batch_size} "
        f"timeout={args.timeout:g}s known_cores={len(library)}",
        flush=True,
    )

    def candidate_batches():
        """边枚举边筛选；每批结束后会使用刚发现的新核筛选下一批。"""
        batch: list[tuple[str, Graph]] = []
        for code, graph in source:
            counts["enumerated"] += 1

            if find_clique(graph, args.d + 1) is not None:
                counts["trivial_clique"] += 1
                continue
            # 极小障碍必连通且最小度至少 d-1；这是完备的必要条件剪枝。
            if not is_connected(graph) or min(row.bit_count() for row in graph) < args.d - 1:
                counts["structural"] += 1
                continue
            if any(contains_subgraph(graph, core) for core in library.values()):
                counts["known_core"] += 1
                continue

            batch.append((code, graph))
            if len(batch) == batch_size:
                yield batch
                batch = []
        if batch:
            yield batch

    def record(result: tuple[str, str, str, Graph, int, bool]) -> None:
        code, status, core_code, core, calls, initially_unsat = result
        counts["solver_calls"] += calls
        if initially_unsat:
            counts["unsat_candidates"] += 1
        if status == "sat":
            counts["sat"] += 1
            return
        if status == "unknown":
            counts["unknown"] += 1
            unknown_codes.add(code)
            return
        if core_code in library:       # 同一批中可能并行提取到同一个核。
            return

        library[core_code] = core
        new_codes[core_code] = core
        counts["new_cores"] += 1
        save_codes(database_path, library)
        save_codes(output_path, new_codes)
        print(
            f"NEW core={core_code} vertices={len(core)} edges={len(edges(core))}",
            flush=True,
        )

    def report_progress() -> None:
        elapsed = time.perf_counter() - started
        print(
            f"enumerated={counts['enumerated']} calls={counts['solver_calls']} "
            f"sat={counts['sat']} unknown={counts['unknown']} "
            f"new={counts['new_cores']} elapsed={elapsed:.1f}s",
            flush=True,
        )

    last_report = 0
    if args.workers == 1:
        initialize_worker(args.d, args.timeout, str(args.labelg))
        for batch in candidate_batches():
            for item in batch:
                record(worker_analyze(item))
            if checkpoint_unknown:
                save_codes(unknown_path, unknown_codes)
            if args.progress and counts["enumerated"] - last_report >= args.progress:
                report_progress()
                last_report = counts["enumerated"]
    else:
        # spawn 避免在复制过的进程状态中复用 Z3；数据库始终只由主进程写。
        context = multiprocessing.get_context("spawn")
        with ProcessPoolExecutor(
            max_workers=args.workers,
            mp_context=context,
            initializer=initialize_worker,
            initargs=(args.d, args.timeout, str(args.labelg)),
        ) as pool:
            for batch in candidate_batches():
                futures = [pool.submit(worker_analyze, item) for item in batch]
                for future in as_completed(futures):
                    record(future.result())
                if checkpoint_unknown:
                    save_codes(unknown_path, unknown_codes)
                if args.progress and counts["enumerated"] - last_report >= args.progress:
                    report_progress()
                    last_report = counts["enumerated"]

    save_codes(database_path, library)
    save_codes(output_path, new_codes)
    save_codes(unknown_path, unknown_codes)

    print("\nDONE:")
    print(f"workers={args.workers}")
    for name, count in counts.items():
        print(f"{name}={count}")
    print(f"database={database_path}")
    print(f"new_cores={output_path}")
    print(f"unknown={unknown_path}")


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()

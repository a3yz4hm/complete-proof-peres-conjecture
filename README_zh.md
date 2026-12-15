# 代码与复现材料

本仓库保存计算源码、图输入、精确证书、坐标数据、运行说明及复核结果。
论文 LaTeX 源码、图片、PDF、排版模板、写作生成脚本和编辑/编译记录仅在本地保存。

- `m3 >= 19` 的[原始独立复核包](ks3-independent-review.zip)及[展开目录](legacy_ks3_independent_review/START_HERE.txt)完整保留。
- `g3 >= 14` 的完整计算材料见[展开目录](g3_lower_bound_14/README.md)和[维护版 ZIP](g3_lower_bound_14_checked.zip)。两套枚举一致，全部 4,429 个较大候选已精确排除。维护版包含证书标签输入校验补丁；原完整 ZIP 含手稿摘录，仅在本地保留。
- [附录 B.2](ks3_b2_degree4/README.md) 提供 24 个顶点、最大度不超过 4 的复核代码和结果。7,093 个骨架中，6,548 个可由固定的稳定横贯直接排除，其余 [545 个](ks3_b2_degree4/results/branches.tsv) 均由逐边分支搜索排除。
- `m3 >= 25` 的完整计算归档因体积较大单独保存，可向作者索取。本次未重跑其全量枚举。
- 六维材料见 [LBPC21](lbpc21_dimension6_uniqueness/lbpc21_reproducibility/README.md)，四维材料见 [four](four/README.md)。计算源码、候选和证书保持，论文文档已从分发版移除。

在 Linux 或 WSL 下从仓库根目录运行以下命令，即可重跑附录 B.2 中最大度不超过 4 的全部搜索，并逐字节比对五份结果文件。

```sh
bash ks3_b2_degree4/replay.sh
```

其他复核命令也在仓库根目录运行，使用 Python 3.12 或以上且不要加 `-O`。

```sh
python -m pip install -r requirements.txt
python tools/check_release.py
python tools/check_ghz3.py
```

回放其他存储证书和完整 CEG18 扩展轨迹：

```sh
python -m pip install -r requirements-extensions.txt
python tools/check_release.py --audit-core --ghz-followup --extensions
```

从两套枚举重新生成 GHZ3 目录，还需 G++ 和 nauty 2.9.3：

```sh
python tools/check_ghz3.py --full --nauty-dir /absolute/path/to/nauty2_9_3
```

已记录的检查包括 1,064 个 LBPC21 排除证书及唯一幸存图、五个 Hermitian GHZ 系统、
LBPC21 坐标、92 项核心精确检查、1,654 个 GHZ 保留家族判定，以及含 14,826 个根、
25,122 个节点的 CEG18 存储扩展轨迹。其他旧包的完整源搜索枚举未在本次重跑。
后续运行默认写入 `results/current/`，既有日志保存在 `results/` 下的对应发布目录。

- [详细复现说明](docs/REPRODUCTION.md)
- [GHZ3 复核说明与补丁范围](docs/GHZ3_VERIFICATION.md)
- [材料分发和实际检查范围](docs/MATERIAL_AVAILABILITY.md)
- [结果与证据对应表](docs/CLAIM_MAP.md)
- [搜索域与重生成步骤](RECONSTRUCTION.txt)
- [精确证书格式](CERTIFICATE_FORMAT.txt)

原始材料摘要及明确排除的文档记录在 `source_archives.json` 和 `g3_source_archive.json`。
第三方依赖源码、许可证及其自带说明保持原样。

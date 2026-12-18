# Complete Proof of the Peres Conjecture for Contextuality

**De-Ze Bu、Fu-Lin Wu、Zhen-Peng Xu**

[arXiv:2612.27917v1](https://arxiv.org/abs/2612.27917v1) · [论文全文](https://arxiv.org/html/2612.27917v1) · [English](README.md) · [BibTeX](README.md#cite-the-paper)

论文证明，在任意维数 $d \ge 3$ 的复希尔伯特空间中，Kochen–Specker（KS）集至少包含 18 条射线。本仓库提供搜索程序、候选图、精确证书和复核脚本。

## 按论文查找

| 论文位置 | 结论 | 复现材料 |
|---|---|---|
| 第 3 节、附录 A.1–A.3 | 五组可实现的十事件 GHZ 图与上下文族中，三组有忠实表示 | [枚举与 Gram 矩阵](lbpc21_dimension6_uniqueness/lbpc21_reproducibility/ten_event_audit/README.md) |
| 附录 A.4 | 三维 GHZ 证明至少需要 14 个事件 | [两套枚举与 4,429 个候选的精确排除](docs/GHZ3_VERIFICATION.md) |
| 第 5 节、附录 B | 三维 KS 集至少包含 25 条射线 | [搜索范围与计数](theory_core/README.md) · [24 阶最大度不超过四的情形](ks3_b2_degree4/README.md) |
| 第 6 节、附录 C | 四维最小 KS 集唯一，为 CEG18 | [基本图、扩展记录与复核程序](four/README.md) |
| 附录 D | 五维 KS 集至少包含 19 条射线 | [共用的 Gram 矩阵和子空间检验](docs/CLAIM_MAP.md#appendix-d) |
| 第 7 节、附录 E | 六维最小 KS 集唯一，为 LBPC21 | [搜索、终端图证书与射线坐标](lbpc21_dimension6_uniqueness/lbpc21_reproducibility/README.md) |

### 三维 KS 搜索的材料范围

$m_3 \ge 25$ 的完整搜索归档体积较大，可向通讯作者 Zhen-Peng Xu 索取。仓库可以独立复现附录 B.2 中最大度不超过四的全部搜索。[早期复核包](ks3-independent-review.zip) 对应的是 $m_3 \ge 19$。各部分的分发范围见[材料说明](docs/MATERIAL_AVAILABILITY.md)，本版已完成的检查见[复核记录](results/README.md)。

## 运行复核

建议使用 Python 3.12 或 3.13 新建虚拟环境，在仓库根目录依次运行以下命令。请保留 Python 断言，勿使用 `-O`。

```sh
python -m pip install -r requirements-extensions.txt
python tools/check_release.py --audit-core --ghz-followup --extensions
python tools/check_ghz3.py
```

第一个脚本先核对文件哈希，再复核证书，包括 1,654 组 GHZ 候选的精确判定和 CEG18 的 25,122 个搜索节点。第二个脚本逐项排除三维 GHZ 候选。两份报告默认写入 `results/current/release_checks.json` 和 `results/current/ghz3/summary.json`。可用 `--output DIRECTORY` 指定其他输出目录。

在 Linux 或 WSL 下，可单独运行附录 B.2 的复核程序。

```sh
bash ks3_b2_degree4/replay.sh
```

程序重新生成 7,093 个三角形骨架，验证其中 6,548 个骨架的通用稳定横贯，对剩余 545 个骨架逐边分支搜索，并将五份输出与参考结果逐字节比对。

[复现指南](docs/REPRODUCTION.md) 列出了编译环境、重新枚举的命令和预期结果。[论文与代码对照表](docs/CLAIM_MAP.md) 说明了各项检查能验证什么，以及旧稿和预印本的计数差异。另见[搜索规则](RECONSTRUCTION.txt)和[证书检验方法](CERTIFICATE_FORMAT.txt)。

引用论文时可使用[英文首页的 BibTeX](README.md#cite-the-paper)。如需复现计算结果，请一并记录所用的 Git 提交号。仓库保留第三方软件原有的许可声明，尚未指定统一的项目许可证。

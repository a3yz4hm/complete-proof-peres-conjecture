#!/usr/bin/env bash
set -euo pipefail

jobs="${SLURM_CPUS_PER_TASK:-1}"
python reproduce.py full --jobs "$jobs" --solver-threads 1

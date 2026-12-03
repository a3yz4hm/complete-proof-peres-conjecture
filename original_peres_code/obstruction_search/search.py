#!/usr/bin/env python3
"""Reproduce the thirteen local obstructions and write their graph6 codes.

Edges mean required orthogonality.  The discovery oracle searches injective,
possibly non-faithful real orthogonal representations of exact rank four.
Every returned obstruction is then reduced and checked by a geometric
argument valid over both R and C in exact rank four.
"""

from __future__ import annotations

import multiprocessing

from obstruction_search.search_core import main


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()

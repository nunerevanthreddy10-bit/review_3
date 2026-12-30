"""Exact SHAP values for a model with a small number of inputs.

With 7 inputs there are only 2**7 = 128 groups of features, so every group can be
evaluated and nothing has to be sampled. The numbers equal those of the `shap`
library's Exact explainer (see tests/test_model.py) without loading it on the server.
"""

from itertools import combinations
from math import factorial

import numpy as np


def exact_shap(predict, x, background):
    """Return (base_value, contributions): base_value + sum(contributions) == predict(x)."""
    x = np.asarray(x, dtype=float)
    background = np.asarray(background, dtype=float)
    n = x.size

    # value[S] = average prediction when the features in S take the student's values
    # and the others take the values of the background students.
    masks = np.array([[(s >> j) & 1 for j in range(n)] for s in range(2**n)], dtype=bool)
    rows = np.where(masks[:, None, :], x, background[None, :, :])
    value = predict(rows.reshape(-1, n)).reshape(2**n, len(background)).mean(axis=1)

    contributions = np.zeros(n)
    for i in range(n):
        others = [j for j in range(n) if j != i]
        for size in range(n):
            weight = factorial(size) * factorial(n - size - 1) / factorial(n)
            for group in combinations(others, size):
                s = sum(1 << j for j in group)
                contributions[i] += weight * (value[s | (1 << i)] - value[s])
    return float(value[0]), contributions

"""Reproduce the low-overlap decomposition, conditional on the fixed reference list."""
from pathlib import Path
import json
import numpy as np
import pandas as pd


def decompose(root):
    drift = root / "p0_customer_drift"
    multi = root / "p0_multiseed"
    t = pd.read_csv(drift / "customer_stability_440.csv")
    assert np.array_equal(t.row, np.arange(1, len(t) + 1))
    ref = t.original.to_numpy()
    size = (ref == 1).sum()
    index = json.loads((multi / "multiseed_labels_index.json").read_text(encoding="utf-8-sig"))
    seeds = index["axis0"]
    M = np.load(multi / "multiseed_labels_full.npy", allow_pickle=False)
    base = np.load(drift / "base2026_labels_full.npy", allow_pickle=False)
    assert M.shape == (len(seeds), 100, len(ref)) and base.shape == M.shape[1:]
    expected = pd.read_csv(multi / "multiseed_cluster_summary.csv")
    reference = pd.read_csv(drift / "drift_expansion_source.csv").sort_values("repeat")
    rows, detail = [], []
    for seed, lab in [(2026, base), *zip(seeds, M)]:
        members = lab == 1
        r = (members & (ref == 1)).sum(axis=1)
        a = (members & (ref != 1)).sum(axis=1)
        a3 = (members & (ref == 3)).sum(axis=1)
        # Integer comparisons implement the strict 0.65 cutoff without rounding.
        low = 100*r < 65*(size+a)
        addition = 100*size < 65*(size+a)
        removal = 100*r < 65*size
        assert (low | ~(addition | removal)).all() and low.any()
        if seed == 2026:
            np.testing.assert_array_equal(np.flatnonzero(low)+1, reference["repeat"])
            np.testing.assert_array_equal(a[low], reference.added)
            np.testing.assert_array_equal(r[low], reference.retained)
            np.testing.assert_array_equal(a3[low], reference.from3)
        else:
            assert low.sum() == expected.query("seed == @seed and cluster == 1").n_low.item()
        counts = [int((low & (addition == h) & (removal == k)).sum())
                  for h, k in [(1, 0), (0, 1), (1, 1), (0, 0)]]
        assert sum(counts) == low.sum()
        rows.append([seed, low.sum(), *counts, addition.sum()/low.sum(),
                     a3[low].sum()/a[low].sum()])
        detail.append(pd.DataFrame(dict(seed=seed, repeat=np.arange(1,len(lab)+1),
            retained=r, added=a, from3=a3, j=r/(size+a), low=low,
            additions_sufficient=addition, removals_sufficient=removal)))
    out = pd.DataFrame(rows, columns="seed low additions_only removals_only either joint additions_share from3_share".split())
    out.to_csv(drift / "low_overlap_summary.csv", index=False, encoding="utf-8-sig")
    pd.concat(detail).to_csv(drift / "low_overlap_rounds.csv", index=False, encoding="utf-8-sig")
    print(out.to_string(index=False))
    return out


if __name__ == "__main__":
    decompose(Path(__file__).resolve().parent)

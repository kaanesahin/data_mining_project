"""Unit test for scripts/describe_clusters.py on a small hand-made table."""

import pandas as pd
import pytest

from scripts.describe_clusters import MEANS, SHARE_YES, describe


def test_shares_and_means_ignore_special_codes():
    """Cluster 0: answers 1, 2, 99 -> 50% yes, mean 1.5. Cluster 1: 1, 1, 95 -> 100% yes."""
    raw = pd.DataFrame({key: [1, 2, 99, 1, 1, 95] for key in [*SHARE_YES, *MEANS]})
    table = describe(raw, pd.Series([0, 0, 0, 1, 1, 1])).set_index("variable")
    assert table.loc["K2Q31A", ["cluster_0", "cluster_1"]].tolist() == pytest.approx([50, 100])
    assert table.loc["CondCnt_23", ["cluster_0", "cluster_1"]].tolist() == pytest.approx([1.5, 1])
    assert table["statistic"].value_counts().to_dict() == {"percent_yes": 7, "mean": 3}

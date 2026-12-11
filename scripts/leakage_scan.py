"""Ham veride sızıntı açısından incelenmesi gereken saf grupları listeler.

Sahip: K3 (Sude ve Halil) | Issue: #14
Çalıştırma: python -m scripts.leakage_scan

En az 30 kayıtta görülen ve hedef ortalaması 0 veya 1 olan değerler listelenir.
Bunlar inceleme adaylarıdır; istatistiksel saflık tek başına sızıntı kanıtı değildir.
Ham verideki özgün kodlar korunur. Dönüşüm, eksik doldurma ve dışlama yapılmaz.
"""

import argparse
from pathlib import Path

import pandas as pd

from src.common.io import load_config, load_raw

RESULT_COLUMNS = ["column", "value", "n", "target_mean"]


def scan_leakage(raw: pd.DataFrame, cfg: dict, min_count: int) -> pd.DataFrame:
    """Yeterli sayıda kayıt içeren, hedefi tek sınıf olan grupları bulur."""
    if min_count < 1:
        raise ValueError("min_count must be at least 1.")

    target_column = cfg["target"]
    target = raw[target_column]

    if target.isna().any() or not target.isin([0, 1]).all():
        raise ValueError("The target must contain only 0 and 1, with no missing values.")

    skip_columns = {target_column, cfg["id_column"]}
    records = []

    for column in raw.columns:
        if column in skip_columns:
            continue

        # Gerçek boş değerler de ayrı grup olarak incelenir; hedef asla doldurulmaz.
        groups = raw.groupby(column, dropna=False, observed=True)[target_column].agg(
            n="size", target_mean="mean"
        )

        candidates = groups.loc[
            (groups["n"] >= min_count) & groups["target_mean"].isin([0.0, 1.0])
        ]

        for value, stats in candidates.iterrows():
            records.append(
                {
                    "column": column,
                    "value": value,
                    "n": int(stats["n"]),
                    "target_mean": float(stats["target_mean"]),
                }
            )

    result = pd.DataFrame(records, columns=RESULT_COLUMNS)

    return result.sort_values(
        ["column", "n"], ascending=[True, False], kind="stable"
    ).reset_index(drop=True)


def main() -> None:
    """Ham veriyi doğrulayarak okur ve tarama sonucunu CSV'ye kaydeder."""
    parser = argparse.ArgumentParser(description="Scan raw feature values for pure target groups.")
    parser.add_argument(
        "--min-count", type=int, default=30, help="Minimum group size (default: 30)."
    )
    args = parser.parse_args()

    if args.min_count < 1:
        parser.error("--min-count must be at least 1.")

    cfg = load_config()
    raw = load_raw(cfg)
    result = scan_leakage(raw, cfg, args.min_count)

    output = Path(cfg["paths"]["leakage_scan"])
    output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(output, index=False, encoding="utf-8-sig")

    print(f"Leakage scan saved: {output}")
    print(f"Minimum group size: {args.min_count}")
    print(f"Flagged groups: {len(result)}")
    print(f"Flagged columns: {result['column'].nunique()}")

    if not result.empty:
        print(result.to_string(index=False))

    print("Review these candidates together with the documented target-based exclusions.")


if __name__ == "__main__":
    main()
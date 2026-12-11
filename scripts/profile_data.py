"""Veri profilini ortak veri katmanıyla çıkarır.

Sahip: K3 (Sude ve Halil) | Issue: #7
Çalıştırma: python -m scripts.profile_data

missing_rate 0-1 aralığındadır; -1 (uygulanamaz) gerçek eksik sayılmaz.
dtype alanları pandas tipidir; continuous/categorical kararı ayrı dosyadadır.
Metin kodları ve boşluklar sadece sayılır; bu script veriyi doldurmaz.
"""

from pathlib import Path

import pandas as pd

from src.common.codes import count_special_codes, map_special_codes
from src.common.io import load_config, load_raw


def build_profile(raw: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Ham ve eşlenmiş veriden her sütun için bir özet satırı üretir."""
    mapped = map_special_codes(raw, cfg)
    counts = count_special_codes(raw, cfg)
    lookup = counts.set_index(["column", "code"])["count"].to_dict()

    code_cfg = cfg["special_codes"]
    codes = list(dict.fromkeys(code_cfg["not_applicable"] + code_cfg["true_missing"]))
    records = []

    for column in raw.columns:
        original = raw[column]
        converted = mapped[column]

        row = {
            "column": column,
            "dtype_raw": str(original.dtype),
            "dtype_mapped": str(converted.dtype),
            "n_rows": len(raw),
            "n_unique_raw": original.nunique(dropna=True),
            "n_unique_mapped": converted.nunique(dropna=True),
            "missing_raw_count": int(original.isna().sum()),
            "missing_count": int(converted.isna().sum()),
            "missing_rate": float(converted.isna().mean()),
            "not_applicable_count": sum(
                lookup.get((column, code), 0) for code in code_cfg["not_applicable"]
            ),
            "is_constant_raw": original.nunique(dropna=False) <= 1,
            "is_constant_mapped": converted.nunique(dropna=False) <= 1,
            "all_missing_mapped": bool(converted.isna().all()),
            "text_blank_count": 0,
        }

        for code in codes:
            row[f"code_{code}_count"] = lookup.get((column, code), 0)
            row[f"text_code_{code}_count"] = 0

        if not pd.api.types.is_numeric_dtype(original):
            text = original.astype("string")
            row["text_blank_count"] = int(text.str.strip().eq("").sum())

            for code in codes:
                row[f"text_code_{code}_count"] = int(text.eq(str(code)).sum())

        records.append(row)

    return pd.DataFrame(records)


def main() -> None:
    """Konfigürasyondaki ham veriyi okuyup profil CSV'sini yazar."""
    cfg = load_config()
    raw = load_raw(cfg)
    profile = build_profile(raw, cfg)

    output = Path(cfg["paths"]["data_profile"])
    output.parent.mkdir(parents=True, exist_ok=True)
    profile.to_csv(output, index=False, encoding="utf-8-sig")

    print(f"Profile saved: {output}")
    print(f"Dataset: {raw.shape[0]} rows, {raw.shape[1]} columns")
    print(f"True missing cells after mapping: {int(profile['missing_count'].sum())}")
    print(f"Not applicable cells: {int(profile['not_applicable_count'].sum())}")

    high_missing = int((profile["missing_rate"] > 0.5).sum())
    print(f"Columns with more than 50% true missing values: {high_missing}")

    print(f"Blank or whitespace-only text cells: {int(profile['text_blank_count'].sum())}")
    print(f"Duplicate rows: {int(raw.duplicated().sum())}")
    print(f"Target distribution: {raw[cfg['target']].value_counts().sort_index().to_dict()}")


if __name__ == "__main__":
    main()

"""Teslim paketi için Data.xlsx dosyasını üretir.

Sayfalar: clean_data, folds, data_dictionary ve exclusions.
Ortak prepare_features fonksiyonu kullanılır; eksikler doldurulmaz.
Sözlükteki doğrulama notları dahil mevcut bilgiler aynen aktarılır.

Sahip: K3 (Halil) | Issue: #24 | Tarih: 14 Aralık 2026
Çalıştırma: python -m scripts.build_data_xlsx
Çıktı: configs/shared/base.yaml içindeki processed_dir altında Data.xlsx
"""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from src.common.exclusion import load_exclusion_table
from src.common.folds import load_folds
from src.common.io import load_config, load_raw
from src.common.preprocess import load_feature_types, prepare_features

DICTIONARY_COLUMNS = ["code", "description", "domain", "type", "special_codes", "source"]


def build_sheets(cfg: dict) -> dict[str, pd.DataFrame]:
    """Mevcut proje verilerinden Excel'e aktarılacak dört tabloyu hazırlar."""
    raw = load_raw(cfg)
    features, target = prepare_features(raw, cfg)
    id_column = cfg["id_column"]

    # Kimlik, özellikler ve hedef aynı ham veri indeksinde birleştirilir.
    clean = pd.concat([raw[[id_column]], features, target.rename(cfg["target"])], axis=1)
    folds = load_folds(cfg)
    if set(folds[id_column]) != set(raw[id_column]):
        raise ValueError("Fold IDs do not match the raw dataset IDs.")

    dictionary = pd.read_csv(
        cfg["paths"]["data_dictionary"],
        dtype=str,
        keep_default_na=False,
        encoding="utf-8-sig",
    )
    if list(dictionary.columns) != DICTIONARY_COLUMNS:
        raise ValueError(f"Data dictionary must have columns {DICTIONARY_COLUMNS}.")
    if dictionary["code"].duplicated().any():
        raise ValueError("Data dictionary contains duplicate feature codes.")
    if set(dictionary["code"]) != set(features.columns):
        raise ValueError("Data dictionary does not match the valid model features.")

    feature_types = load_feature_types(cfg)
    actual_types = dictionary.set_index("code")["type"]
    if not actual_types.reindex(features.columns).equals(feature_types.reindex(features.columns)):
        raise ValueError("Data dictionary types do not match feature_types.csv.")

    return {
        "clean_data": clean,
        "folds": folds,
        "data_dictionary": dictionary,
        "exclusions": load_exclusion_table(cfg),
    }


def write_workbook(sheets: dict[str, pd.DataFrame], output: Path) -> None:
    """Tabloları yazar; eksik hücreleri boş bırakır ve başlıklara filtre ekler."""
    if output.suffix.lower() != ".xlsx":
        raise ValueError("Output file must have the .xlsx extension.")
    output.parent.mkdir(parents=True, exist_ok=True)

    # Dosya tamamen yazıldıktan sonra hedefe taşınır; yarım dosya bırakılmaz.
    with TemporaryDirectory(prefix="data_xlsx_", dir=output.parent) as temporary:
        temporary_path = Path(temporary) / "Data.xlsx"
        with pd.ExcelWriter(temporary_path, engine="openpyxl") as writer:
            for name, table in sheets.items():
                table.to_excel(writer, sheet_name=name, index=False, na_rep="")
                sheet = writer.sheets[name]
                sheet.freeze_panes = "B2" if name == "clean_data" else "A2"
                sheet.auto_filter.ref = sheet.dimensions
        temporary_path.replace(output)


def main() -> None:
    """Ortak konfigürasyonu okur ve dört sayfalık Excel dosyasını oluşturur."""
    parser = argparse.ArgumentParser(
        description="Export the project data to a four-sheet workbook."
    )
    parser.add_argument("--output", type=Path, help="Output .xlsx path, relative to the repo root.")
    args = parser.parse_args()
    cfg = load_config()
    default_output = Path(cfg["paths"]["processed_dir"]) / "Data.xlsx"
    output = args.output if args.output is not None else default_output
    sheets = build_sheets(cfg)
    write_workbook(sheets, output)

    print(f"Workbook saved: {output}")
    for name, table in sheets.items():
        print(f"{name}: {len(table)} rows, {len(table.columns)} columns")
    print("Missing values were left blank; no imputation or scaling was applied.")


if __name__ == "__main__":
    main()

"""架空の注文を dlt でロードし、dbt で変換・検証する。AWSには接続しない。"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

# インポート前に設定し、利用状況の送信を無効にする。
os.environ["RUNTIME__DLTHUB_TELEMETRY"] = "false"
os.environ["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"

import dlt
import duckdb


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-dir", type=Path, default=Path(".runtime"))
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    runtime = args.runtime_dir.resolve()
    runtime.mkdir(parents=True, exist_ok=True)
    db_path = runtime / "orders.duckdb"
    os.environ["HANDSON_RUNTIME_DIR"] = str(runtime)
    os.environ["HANDSON_DB_PATH"] = str(db_path)
    os.environ["DBT_TARGET_PATH"] = str(runtime / "target")
    os.environ["DBT_LOG_PATH"] = str(runtime / "logs")
    records = json.loads((root / "data/orders.json").read_text())
    pipeline = dlt.pipeline(
        pipeline_name="orders_handson",
        pipelines_dir=str(runtime / "pipelines"),
        destination=dlt.destinations.duckdb(str(db_path)),
        dataset_name="raw",
    )
    # 全量スナップショットを置換。再実行で注文が重複しない。
    info = pipeline.run(records, table_name="orders", write_disposition="replace")
    print(info)
    dbt_binary = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    if not dbt_binary.exists():
        raise RuntimeError("同じ仮想環境に dbt-duckdb をインストールしてください")
    subprocess.run(
        [str(dbt_binary), "build", "--project-dir", str(root), "--profiles-dir", str(root)],
        cwd=root, check=True,
    )
    with duckdb.connect(str(db_path), read_only=True) as connection:
        raw_count = connection.sql("select count(*) from raw.orders").fetchall()[0][0]
        rows = connection.sql(
            "select cast(ordered_date as varchar), paid_order_count, sales_yen "
            "from analytics.daily_sales order by ordered_date"
        ).fetchall()
    expected = [("2026-12-12", 1, 3000), ("2026-12-13", 1, 2000)]
    if raw_count != 4 or rows != expected:
        raise AssertionError(f"Unexpected result: raw_count={raw_count}, daily_sales={rows}")
    print(json.dumps({"raw_count": raw_count, "daily_sales": rows, "result": "PASS"}, ensure_ascii=False))


if __name__ == "__main__":
    main()

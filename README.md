# dlt-dbt-duckdb-handson

dltで架空の注文をDuckDBに取り込み、dbtで日次売上に変換・テストする、入門用の最小サンプルです。すべてローカルで動き、クラウドのアカウントや認証情報は使いません。

⚠️ブログ記事の執筆時点（2026年12月）のサンプルです。継続的な更新は予定していません。

## 必要なもの

- Python 3.12

dlt、dbt、DuckDBは、次の「動かす」の手順でまとめてインストールされます。個別に用意する必要はありません。

確認した環境はmacOS / Apple Siliconで、主なツールのバージョンは次のとおりです。

| ツール | バージョン |
| --- | --- |
| dlt | 1.33.0 |
| dbt-core | 1.12.8 |
| dbt-duckdb | 1.11.1 |
| DuckDB | 2.0.1 |

間接的な依存も含む全パッケージのバージョンは [requirements-lock.txt](requirements-lock.txt) に固定しています。

## 動かす

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-lock.txt
.venv/bin/python run.py
```

dltのロード、`dbt build`（2モデル・10データテスト）、件数と売上の照合を順に実行します。成功すると、最後に次が表示されます。

```json
{"raw_count": 4, "daily_sales": [["2026-12-12", 1, 3000], ["2026-12-13", 1, 2000]], "result": "PASS"}
```

## 異常系も確認する

```sh
.venv/bin/python verify.py
```

正常ロード → 再実行 → 金額を負数に変更して `dbt build` → 正常データで復旧、の順に確認します。負金額で `dbt build` が失敗するのは期待どおりの結果です。ログと判定結果は `.runtime/evidence/` に残ります。判定にassertを使うため、`python -O` では実行しないでください。

## 構成

| ファイル | 役割 |
| --- | --- |
| `data/orders.json` | 架空の注文4件 |
| `run.py` | ロード → `dbt build` → 結果の照合 |
| `verify.py` | 異常系と復旧を含む確認 |
| `dbt_project.yml` / `profiles.yml` | dbtの設定とDuckDBへの接続 |
| `models/` | 変換SQLと、ソース・モデルのテスト定義 |
| `tests/` | 負金額を検出する独自テスト |
| `requirements-lock.txt` | 検証時の全パッケージのロックファイル（インストールに使用） |
| `requirements.txt` | 直接指定しているパッケージ |

## 注意

- DBやログは `.runtime/` に作られます。`raw.orders` は実行のたびに全量置換されるため、`--runtime-dir` に既存の `orders.duckdb` がある場所を指定しないでください。
- 片付けるときは `.runtime/` と `.venv/` を削除します。
- 増分ロード、同時実行、本番運用は対象外です。

以上

"""正常系、負金額の検出、全量置換による復旧を実際のCLIで確認する。"""
import json
import os
from pathlib import Path
import subprocess
import sys

import duckdb

ROOT = Path(__file__).resolve().parent
RUNTIME = ROOT / '.runtime'
EVIDENCE = RUNTIME / 'evidence'


def run_logged(command, name, env=None):
    with (EVIDENCE / f'{name}.log').open('w') as log:
        return subprocess.run(command, cwd=ROOT, env=env, stdout=log,
                              stderr=subprocess.STDOUT, check=False).returncode


def check_normal(name):
    code = run_logged([sys.executable, str(ROOT / 'run.py'),
                       '--runtime-dir', str(RUNTIME)], name)
    if code != 0:
        raise AssertionError(f'{name}: 終了コード{code}。evidenceのログを確認してください')
    results = json.loads((RUNTIME / 'target/run_results.json').read_text())['results']
    tests = [r for r in results if r['unique_id'].startswith('test.')]
    models = [r for r in results if r['unique_id'].startswith('model.')]
    assert len(tests) == 10 and all(r['status'] == 'pass' for r in tests)
    assert len(models) == 2 and all(r['status'] == 'success' for r in models)
    (EVIDENCE / f'{name}-run_results.json').write_text(json.dumps(results, indent=2))


def check_negative():
    with duckdb.connect(str(RUNTIME / 'orders.duckdb')) as connection:
        connection.execute('update raw.orders set amount_yen = -1 where order_id = 1')
    env = dict(os.environ, HANDSON_DB_PATH=str(RUNTIME / 'orders.duckdb'),
               DBT_SEND_ANONYMOUS_USAGE_STATS='false',
               DBT_TARGET_PATH=str(RUNTIME / 'negative-target'),
               DBT_LOG_PATH=str(RUNTIME / 'negative-logs'))
    binary = Path(sys.executable).parent / ('dbt.exe' if os.name == 'nt' else 'dbt')
    code = run_logged([str(binary), 'build', '--project-dir', str(ROOT),
                       '--profiles-dir', str(ROOT)], 'negative', env)
    results = json.loads((RUNTIME / 'negative-target/run_results.json').read_text())['results']
    failures = [r for r in results if r['status'] == 'fail']
    assert code == 1, f'負金額の検出時に終了コード1を期待: {code}'
    assert len(failures) == 1
    assert failures[0]['unique_id'] == 'test.orders_handson.assert_nonnegative_amount'
    assert failures[0]['failures'] == 1
    assert any(r['unique_id'].startswith('model.orders_handson.daily_sales')
               and r['status'] == 'skipped' for r in results)
    with duckdb.connect(str(RUNTIME / 'orders.duckdb'), read_only=True) as connection:
        # buildの失敗は既存の集計テーブルを削除しない。
        rows = connection.sql('select sales_yen from analytics.daily_sales order by ordered_date').fetchall()
    assert rows == [(3000,), (2000,)]
    return {'exit_code': code, 'negative_rows': 1, 'daily_sales': 'skipped',
            'previous_sales_table_remains': True}


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    # 途中失敗した実行を、前回の成功結果で判断させない。
    (EVIDENCE / 'summary.json').unlink(missing_ok=True)
    check_normal('initial')
    check_normal('repeat')
    try:
        negative = check_negative()
    finally:
        check_normal('restored')
    result = {'normal': 'PASS', 'repeat': 'PASS', 'negative': negative,
              'restored': 'PASS', 'models': 2, 'data_tests': 10}
    (EVIDENCE / 'summary.json').write_text(json.dumps(result, indent=2))
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()

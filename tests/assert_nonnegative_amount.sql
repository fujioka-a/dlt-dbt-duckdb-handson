-- 金額の異常を取り込み先で検出し、dbt build を失敗させる。
select *
from {{ source('raw', 'orders') }}
where amount_yen < 0

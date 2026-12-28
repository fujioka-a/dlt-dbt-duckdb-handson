-- このサンプルの売上定義: paid のみ。税・返金・為替は扱わない。
select
    ordered_date,
    count(*) as paid_order_count,
    sum(amount_yen) as sales_yen
from {{ ref('stg_orders') }}
where status = 'paid'
group by ordered_date

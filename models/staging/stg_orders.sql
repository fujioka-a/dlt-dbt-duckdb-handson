select
    order_id,
    cast(ordered_at as date) as ordered_date,
    status,
    amount_yen
from {{ source('raw', 'orders') }}

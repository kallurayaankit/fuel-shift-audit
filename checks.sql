-- Return one decision per flagged shift, preserving overlapping failures.
WITH decisions AS (
    SELECT id, site,
           closing - (opening + delivery - sales) AS delta,
           closing IS NULL AS missing,
           closing < 0 OR closing > 40000 AS capacity,
           ABS(closing - (opening + delivery - sales)) > 50 AS variance
    FROM shifts
)
SELECT id, site, delta, missing, COALESCE(capacity, 0), COALESCE(variance, 0)
FROM decisions
WHERE missing OR capacity OR variance
ORDER BY id;

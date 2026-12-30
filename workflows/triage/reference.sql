-- Independent batch reference. Expected decisions are never query inputs.
WITH seen AS (
  SELECT *, max(seq) OVER (
      PARTITION BY job ORDER BY arrival
      ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
  ) AS watermark FROM events
), accepted AS (
  SELECT * FROM seen WHERE (watermark IS NULL OR seq > watermark)
                              AND signal <> 'finished'
), changes AS (
  SELECT arrival, signal,
         lag(signal,1,'verified') OVER (PARTITION BY job ORDER BY arrival) AS prior
  FROM accepted
)
SELECT s.arrival,
  CASE WHEN s.seq <= s.watermark THEN 'replay'
       WHEN s.signal = 'finished' THEN 'hold'
       WHEN s.signal = c.prior THEN 'quiet'
       WHEN s.signal = 'verified' THEN 'recover'
       WHEN c.prior = 'verified' THEN 'open'
       WHEN s.signal = 'critical' THEN 'escalate'
       ELSE 'update' END AS decision
FROM seen s LEFT JOIN changes c USING (arrival)
ORDER BY s.arrival;

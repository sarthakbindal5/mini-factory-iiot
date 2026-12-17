# Load test results

All services ran on one MacBook Air (Apple Silicon): the OPC UA server, edge gateway and
ingestor as Python processes, and Mosquitto, TimescaleDB and Grafana in Docker.

Each simulated machine changes 2 tags every second (Temperature, SpindleRPM), so the
expected load is about 2 messages per second per machine. PartCount adds about 0.05 per
machine per second, and State and Alarm only change on faults.

## How it was measured

- **Throughput:** rows written to `telemetry` per second, from the database itself.
- **Latency:** p95 of `ingested_at - time`, i.e. from the gateway reading a value over
  OPC UA to the row being committed in TimescaleDB.
- Each run used the steady state after startup. Runs from 200 machines up were measured
  over the last 1 minute so the window did not mix two runs.

```sql
SELECT count(*) AS readings,
       round(count(*) / 60.0, 1) AS per_sec,
       round(percentile_cont(0.95) WITHIN GROUP
             (ORDER BY extract(epoch FROM ingested_at - time) * 1000)::numeric) AS p95_latency_ms
FROM telemetry
WHERE time > now() - interval '1 minute';
```

## Results

| Machines | Tags | Expected msgs/sec | Measured msgs/sec | p95 latency | Batch window | Result |
| --- | --- | --- | --- | --- | --- | --- |
| 50 | 250 | ~100 | 101 | 989 ms | 1 s | Keeps up, no loss |
| 100 | 500 | ~200 | 200 | 989 ms | 1 s | Keeps up, no loss |
| 200 | 1,000 | ~400 | 394 | 1,004 ms | 1 s | Keeps up, no loss |
| 500 | 2,500 | ~1,000 | 952 | 1,060 ms | 1 s | First strain, about 5% short |
| 50 | 250 | ~100 | 100 | 201 ms | 0.2 s | Keeps up, 5x lower latency |

## Findings

1. **Throughput scales linearly up to 200 machines** (1,000 tags, about 400 msgs/sec)
   with no data loss between the gateway and the database.
2. **500 machines is the first sign of the limit** on a single laptop: throughput lands
   about 5% below expected and p95 latency rises for the first time. The most likely
   cause is the simulator's update loop, which updates machines one at a time over
   OPC UA; once a full pass takes longer than a second, machines produce fewer updates.
   Confirming this means comparing the gateway's own msgs/sec with the database rate
   at 500 machines, which is the next test to run.
3. **Latency is dominated by the ingestor's batch window, not the pipeline.** With
   1-second batches, p95 is about 1 s at every load level. Cutting the window to 0.2 s
   dropped p95 from 989 ms to 201 ms with no change in throughput.
4. **The tradeoff:** smaller batches mean 5x more database round trips. That is cheap at
   50 machines but would cost more at high load. A common middle ground is to flush when
   a batch reaches N rows or T seconds, whichever comes first.

## Next tests

- Record the gateway's msgs/sec at 500 machines to confirm where the bottleneck sits.
- Run 1,000 machines to find a clear breaking point.
- Make the simulator update machines concurrently (`asyncio.gather`) and rerun 500.
- Add size-or-time batch flushing to the ingestor and compare latency at 500 machines.
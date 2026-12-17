# Mini Factory IIoT Pipeline

A small version of a real factory data stack: simulated CNC machines publish over
**OPC UA**, an edge gateway forwards their data to **MQTT**, an ingestor stores it in a
**TimescaleDB** historian, and **Grafana** shows live dashboards and sends alerts to
Discord when a machine overheats.

Tested up to 500 machines (2,500 tags, about 950 msgs/sec) on one laptop. See
[RESULTS.md](RESULTS.md).

![Line 1 dashboard during an overheat and a spindle jam](docs/dashboard.png)

![Discord alert for cnc2 overheating](docs/discord-alert.png)

## Architecture

```mermaid
flowchart LR
    I[inject.py<br/>fault injection] -->|writes FaultMode| S
    S[OPC UA server<br/>opcua_server.py + sim.py] -->|OPC UA subscription| G[Edge gateway<br/>gateway.py]
    G -->|MQTT QoS 1| B[Mosquitto broker]
    B -->|subscribes plant/#| N[Ingestor<br/>ingestor.py]
    N -->|batch inserts| D[(TimescaleDB<br/>historian)]
    D -->|SQL| F[Grafana<br/>dashboards + alerts]
    F -->|webhook| X[Discord]
```

| Component | What it does |
| --- | --- |
| `sim.py` | Simulates a CNC machine: temperature, spindle speed, part count, state and alarms, with four fault modes (`none`, `overheat`, `jam`, `wear`) |
| `opcua_server.py` | Exposes N machines as an OPC UA address space: `Line1 > cncN > Temperature, SpindleRPM, PartCount, State, Alarm, FaultMode` |
| `gateway.py` | Subscribes to tag changes over OPC UA and republishes them to MQTT topics like `plant/line1/cnc1/Temperature` |
| `ingestor.py` | Subscribes to `plant/#` and writes readings to TimescaleDB in 1-second batches |
| `inject.py` | Writes a machine's `FaultMode` tag over OPC UA to trigger a fault, the way an engineer changes a setpoint |
| `db/schema.sql` | Two hypertables: `telemetry` (numbers) and `events` (state changes and alarms) |
| `grafana/dashboard.json` | Exported "Line 1 overview" dashboard |

## Quickstart

Requires Docker Desktop and Python 3.12.

```bash
git clone https://github.com/sarthakbindal5/mini-factory-iiot.git
cd mini-factory-iiot
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

docker compose up -d          # Mosquitto, TimescaleDB, Grafana
```

Then start each in its own terminal (with the venv active), in this order:

```bash
python ingestor.py
python opcua_server.py        # N_MACHINES=50 python opcua_server.py for more machines
python gateway.py
```

Open Grafana at http://localhost:3000 (admin / admin on first login), add a PostgreSQL
data source (host `timescaledb:5432`, database `factory`, user `postgres`, password
`factory`, TLS off, TimescaleDB on), then import `grafana/dashboard.json`.

## Try a fault

```bash
python inject.py cnc2 overheat   # temperature climbs past 90 C, OVER_TEMP alarm, Discord alert
python inject.py cnc3 jam        # spindle drops to 0 rpm, state FAULT, part count stops
python inject.py cnc1 wear       # slow temperature drift, the early warning predictive maintenance looks for
python inject.py cnc2 none       # back to normal, alert resolves
```

## Dashboard and alerting

- **Temperature by machine** with a 90 C danger zone
- **Spindle speed**, with gaps filled by the last known value so a jam shows as a flat 0
- **Parts made** in the selected time range
- **Current machine status**, the latest State and Alarm per machine
- **Alarm log**, every alarm in the time range

The **Machine overheating** alert checks every 10 seconds, fires when a machine's maximum
temperature over the last 30 seconds stays above 90 C for 30 seconds, and alerts each
machine separately (`machine` label). Notifications go to a Discord webhook, including a
"Resolved" message when the machine cools down.

## Results

| Machines | Measured msgs/sec | p95 latency | Result |
| --- | --- | --- | --- |
| 50 | 101 | 989 ms | Keeps up |
| 100 | 200 | 989 ms | Keeps up |
| 200 | 394 | 1,004 ms | Keeps up |
| 500 | 952 | 1,060 ms | First strain, about 5% short |
| 50, 0.2 s batches | 100 | 201 ms | 5x lower latency |

Latency is mostly the ingestor's 1-second batch window: shrinking it to 0.2 s cut p95
latency from 989 ms to 201 ms. Full method and findings in [RESULTS.md](RESULTS.md).

## Design decisions

- **MQTT between the gateway and the database.** The gateway does not know who consumes
  its data. The ingestor, a dashboard or an AI maintenance assistant can all subscribe
  to the same topics without changing the gateway.
- **ISA-95 style topics** (`plant/line/machine/tag`), so a consumer can subscribe to a
  whole line with `plant/line1/#`.
- **OPC UA subscriptions, not polling.** Values are pushed only when they change, which
  saves bandwidth. Dashboards fill the gaps with the last known value.
- **QoS 1 and retained State and Alarm messages.** The broker confirms delivery, and a
  consumer that connects late still gets each machine's current state immediately.
- **Narrow tables** (one row per reading). Adding a new sensor never needs a schema change.
- **Batch inserts.** One database round trip per second instead of one per message, at
  the cost of up to about 1 s of latency.
- **Alert query returns one row per machine** so Grafana gets a `machine` label for each
  result. A time series query aliased as `metric` gave no labels and the rule errored
  with "duplicate results with labels {}".

## What I would do next

- Store-and-forward in the gateway so messages survive a broker outage (today they are lost)
- Concurrent machine updates in the simulator and size-or-time batch flushing in the ingestor
- Dockerize the Python services so everything starts with one `docker compose up`
- MQTT authentication and TLS, OPC UA certificates, and a read-only Grafana database user
- Sparkplug B payloads and an Ignition Perspective screen reading the same OPC UA server
- TimescaleDB continuous aggregates for fast dashboards over weeks of data

## Tech stack

Python 3.12, asyncua, paho-mqtt, psycopg 3, Eclipse Mosquitto 2, TimescaleDB (PostgreSQL 16),
Grafana, Docker Compose.
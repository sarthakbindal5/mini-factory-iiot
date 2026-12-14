CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Numbers: temperature, rpm, part count
CREATE TABLE IF NOT EXISTS telemetry (
    time    TIMESTAMPTZ NOT NULL,
    line    TEXT NOT NULL,
    machine TEXT NOT NULL,
    tag     TEXT NOT NULL,
    value   DOUBLE PRECISION,
    ingested_at TIMESTAMPTZ DEFAULT now()   -- lets you measure pipeline latency
);
SELECT create_hypertable('telemetry', 'time', if_not_exists => TRUE);
CREATE INDEX IF NOT EXISTS telemetry_machine_tag_time ON telemetry (machine, tag, time DESC);

-- Text: state changes and alarms
CREATE TABLE IF NOT EXISTS events (
    time    TIMESTAMPTZ NOT NULL,
    line    TEXT NOT NULL,
    machine TEXT NOT NULL,
    tag     TEXT NOT NULL,
    value   TEXT
);
SELECT create_hypertable('events', 'time', if_not_exists => TRUE);
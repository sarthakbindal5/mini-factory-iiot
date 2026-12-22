-- Work orders: past history the copilot can learn from, plus new ones it files
CREATE TABLE IF NOT EXISTS work_orders (
    id           SERIAL PRIMARY KEY,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    machine      TEXT NOT NULL,
    issue        TEXT NOT NULL,
    action_taken TEXT,
    priority     TEXT NOT NULL DEFAULT 'medium',   -- low | medium | high
    status       TEXT NOT NULL DEFAULT 'open',     -- open | closed
    created_by   TEXT NOT NULL DEFAULT 'technician'
);

INSERT INTO work_orders (created_at, machine, issue, action_taken, priority, status) VALUES
 (now() - interval '41 days', 'cnc2', 'SPINDLE_JAM during roughing pass, spindle stopped', 'Cleared chip buildup in tool holder, replaced chipped end mill, ran 2 test parts', 'high', 'closed'),
 (now() - interval '33 days', 'cnc1', 'OVER_TEMP alarm, spindle reached 94 C', 'Coolant concentration was 3%, topped up to 7% and cleaned coolant filter', 'high', 'closed'),
 (now() - interval '27 days', 'cnc3', 'Spindle temperature creeping up about 2 C per hour over a shift, no alarm', 'Spindle bearing grease degraded, re-greased bearings and scheduled bearing replacement', 'medium', 'closed'),
 (now() - interval '19 days', 'cnc2', 'OVER_TEMP alarm after long cycle at max rpm', 'Blocked coolant nozzle, cleared nozzle and verified flow', 'high', 'closed'),
 (now() - interval '8 days',  'cnc1', 'SPINDLE_JAM after tool change', 'Tool not seated in holder, reseated tool and checked drawbar clamping force', 'high', 'closed'),
 (now() - interval '3 days',  'cnc3', 'Part count lower than planned, no alarms', 'Operator paused machine for material shortage, no fault found', 'low', 'closed');

# Line 1 Overview

Line 1 has CNC milling machines named cnc1, cnc2, cnc3 and so on.

## Normal operating values
- Spindle speed: about 12,000 rpm, varying by about plus or minus 300 rpm.
- Spindle temperature: 60 to 70 C while running.
- Cycle time: one part every 20 seconds (3 parts per minute).

## States and alarms
- State RUNNING: producing parts.
- State FAULT: stopped because of a fault. See the spindle jam manual.
- Alarm OVER_TEMP: spindle above 90 C. See the spindle overheating manual.
- Alarm SPINDLE_JAM: spindle stopped during a cycle.
- No alarm but a slow temperature rise: see the bearing wear manual.

## Work orders
Every fix should be recorded as a work order with the machine, the issue,
the action taken and a priority of low, medium or high.

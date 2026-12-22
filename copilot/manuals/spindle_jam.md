# CNC Spindle Jam (alarm SPINDLE_JAM, state FAULT)

## What the alarm means
SPINDLE_JAM is raised when the spindle stops while a cycle is running. The
machine goes to FAULT, spindle speed drops to 0 rpm and part count stops.

## Most common causes, in order
1. Chip buildup around the tool or tool holder.
2. Broken or chipped cutting tool.
3. Tool not seated correctly after a tool change (check drawbar clamping force).
4. Feed rate too high for the material.

## Troubleshooting steps
1. Press emergency stop and lock out the machine before opening the enclosure.
2. Inspect the tool. Replace it if it is broken or chipped.
3. Clear chips from the tool holder, spindle nose and work area.
4. Reseat the tool and verify drawbar clamping force.
5. Reset the alarm and run one test part at 50 percent feed rate before
   returning to normal production.

## Priority
SPINDLE_JAM is high priority because the machine produces no parts until it is cleared.

# CNC Spindle Overheating (alarm OVER_TEMP)

## What the alarm means
OVER_TEMP is raised when spindle temperature goes above 90 C. Normal operating
temperature for the line's CNC machines is 60 to 70 C at about 12,000 rpm.
Running above 90 C for long periods damages spindle bearings and causes
dimensional errors in parts because of thermal growth.

## Most common causes, in order
1. Low coolant level or wrong coolant concentration (target 6 to 8 percent).
2. Blocked coolant nozzle or clogged coolant filter.
3. Long cycles at maximum rpm without a cool-down period.
4. Worn spindle bearings (usually shows as a slow temperature rise over days first).

## Troubleshooting steps
1. Check the temperature trend. A jump within minutes points to coolant flow;
   a slow climb over hours points to bearings.
2. Check coolant level and measure concentration with a refractometer.
3. Inspect and clean the coolant nozzle and filter.
4. Run the spindle at 50 percent speed for 10 minutes and confirm the
   temperature returns to the 60 to 70 C range.
5. If temperature stays above 85 C after steps 2 to 4, stop the machine and
   escalate to maintenance for a bearing inspection.

## Priority
OVER_TEMP is high priority. Do not keep producing parts above 90 C.

# 2-Week Execution Plan

## Week 1
1. Day 1
- Verify wiring and sensor pin mapping on KidBright ESP32.
- Flash firmware and test local serial output.
- Start backend and test `/ingest` with one sample payload.

2. Day 2-3
- Pilot run (1-minute interval).
- Check for missing timestamps and outlier values.
- Tune sensor smoothing and sound calibration constants.

3. Day 4-5
- Start continuous collection.
- Ensure rush-hour windows are captured.
- Build daily QA summary: total rows, missing rows, min/max per sensor.

## Week 2
1. Day 6-10
- Continue collection with stable setup.
- Fetch weather historical data for matching timestamps.
- Acquire BTS passenger statistics and align granularity.

2. Day 11-12
- Aggregate to BTS reporting window (hour/day as available).
- Create labels Low/Medium/High from passenger counts (for example percentile split).

3. Day 13
- Train baseline model (logistic regression or decision tree).
- Compute baseline metrics (accuracy, F1, confusion matrix).

4. Day 14
- Final report draft: method, results, error sources, improvement plan.
- Demo API endpoints with sample outputs.

## Daily QA Checklist
- Expected rows/day close to 1,440
- No long gaps > 3 minutes
- Sensor values within valid ranges
- Clock timestamp is correct (timezone +07:00)
- Device online status monitored

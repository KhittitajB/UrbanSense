# Sensor Data Schema (v1)

## Sampling Policy
- Interval: 1 minute
- Expected records/day: 1,440

## Canonical JSON Payload
```json
{
  "device_id": "kidbright-esp32-01",
  "station_id": "BTS-XXX",
  "timestamp": "2026-03-16T08:12:00+07:00",
  "temperature_c": 31.2,
  "humidity_pct": 64.5,
  "sound_raw": 1580,
  "sound_db_est": 68.2,
  "is_rush_hour": true,
  "firmware_version": "0.1.0"
}
```

## Field Definitions
- `device_id` (string): Unique hardware identifier.
- `station_id` (string): Station label.
- `timestamp` (string, ISO 8601): Device measurement time in local timezone.
- `temperature_c` (float): Celsius from KY-015.
- `humidity_pct` (float): Relative humidity percent from KY-015.
- `sound_raw` (int): ESP32 ADC raw value from KY-038.
- `sound_db_est` (float): Approximate dB after calibration.
- `is_rush_hour` (bool): Derived from local hour.
- `firmware_version` (string): Firmware release tag.

## Validation Rules
- `temperature_c` in [10, 50]
- `humidity_pct` in [10, 100]
- `sound_raw` in [0, 4095]
- Reject missing `device_id`, `station_id`, or `timestamp`

## Storage Table (suggested)
`readings`
- id (integer primary key)
- device_id (text)
- station_id (text)
- timestamp (text)
- temperature_c (real)
- humidity_pct (real)
- sound_raw (integer)
- sound_db_est (real)
- is_rush_hour (integer)
- firmware_version (text)
- created_at (text default current timestamp)

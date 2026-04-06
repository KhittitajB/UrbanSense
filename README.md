# UrbanSense IoT Draft (KidBright ESP32)

This repository contains a practical starter draft for your BTS crowd-density project.

## Goal
Estimate station crowd level (Low/Medium/High) from environmental sensor signals:
- Temperature
- Humidity
- Sound level

Sampling interval is fixed at 1 minute from one KidBright ESP32 device.

## Proposed Architecture
1. Device layer (KidBright ESP32)
   - Read KY-015 and KY-038 every 60 seconds.
   - Attach timestamp and station metadata.
   - Send JSON payload to backend API.
2. Backend layer (FastAPI)
   - Accept sensor payloads at `/ingest`.
   - Store in SQLite for development.
   - Provide latest data and simple crowd estimate endpoint.
3. Analysis layer
   - Join sensor data with BTS statistics and weather data.
   - Train baseline classifier for Low/Medium/High.

## Project Structure
- `proposal.md` - Original proposal.
- `data/schema.md` - Canonical data schema and validation rules.
- `firmware/kidbright_esp32/kidbright_esp32.ino` - Device firmware template.
- `backend/app.py` - FastAPI ingestion and API starter.
- `backend/requirements.txt` - Python dependencies.
- `plan/2-week-plan.md` - Execution checklist for data collection and baseline model.

## What You Need To Fill In
Before flashing firmware, update these in `firmware/kidbright_esp32/kidbright_esp32.ino`:
- Wi-Fi SSID and password
- API URL
- Station ID and Device ID
- Pin mapping for DHT and sound sensor based on your KidBright board schema

## Quick Start (Backend)
1. Create and activate a Python environment.
2. Install dependencies:
   - `pip install -r backend/requirements.txt`
3. Run API:
   - `uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000`

## Quick Start (Firmware)
1. Open `firmware/kidbright_esp32/kidbright_esp32.ino` in Arduino IDE or PlatformIO.
2. Install required libraries:
   - DHT sensor library
   - ArduinoJson
3. Set board to ESP32-compatible KidBright target.
4. Update pin definitions to match your board schema.
5. Flash and monitor serial output.

## Suggested Immediate Next Actions
1. Send your exact KidBright pin schema (which GPIO is wired to KY-015 and KY-038).
2. We finalize firmware pin constants and sensor calibration.
3. Deploy the backend on your laptop/cloud and run a 2-3 day pilot.
4. Validate data completeness before starting full 2-week collection.

# 1. Overview

This project aims to estimate crowd density in Bangkok Skytrain (BTS) stations by analyzing environmental sensor data. Sensors will measure factors such as temperature, humidity, and sound levels at different times of day, especially during rush hours and normal periods. The collected data will be compared with official BTS/MRTA passenger statistics to determine whether environmental conditions can reliably indicate crowd density. The goal is for us to be able to analyze the crowd density of passengers on a train station without directly counting passengers.

---

# 2. Problems We Aim to Solve

Monitoring crowd density in public transportation systems is important for improving passenger experience, operational planning, and safety. However, directly counting passengers often requires expensive infrastructure such as cameras, dedicated counting systems, or manual monitoring.

In busy transportation hubs such as BTS stations, installing and maintaining these systems can be costly and complex. Additionally, privacy concerns may arise when using camera-based monitoring solutions.

This project aims to explore whether environmental indicators such as temperature, humidity, and sound levels can serve as indirect signals of crowd density. By analyzing these factors, it may be possible to estimate how crowded a station is without directly tracking or counting passengers.

---

# 3. Expected Outcome

The expected outcome of this project is a system that can estimate crowd density at BTS stations using environmental sensor data. By analyzing patterns in temperature, humidity, and sound levels during different times of the day, the system may be able to identify correlations between environmental conditions and passenger density.

The project also aims to evaluate how reliable these indicators are when compared with official passenger statistics. If a meaningful relationship is found, the approach could offer a simpler and lower-cost method for monitoring crowd levels in transportation environments.

---

# 4. Primary Data Sources

Primary data will be collected using sensors deployed at selected BTS connector stations.

The sensors will measure environmental indicators such as:

* Temperature
* Humidity
* Ambient sound level

These measurements will be recorded at different time intervals, particularly during rush hours (**7 am - 9 am** or **4 pm to 7 pm**) and non-rush periods, to analyze patterns related to passenger density.

## 4.1 Sensors Used

| Data Collected           | Sensor                                      |
| ------------------------ | ------------------------------------------- |
| Temperature and Humidity | 1x Temperature and Humidity Sensor (KY-015) |
| Ambient Sound Level      | 1x Microphone Sound (KY-038)                |

---

# 5. Secondary Data Sources

Secondary data will be used to validate and compare the sensor measurements with actual passenger flow statistics.

## Sources Include

* **[BTS Skytrain Passenger Statistics](https://www.mrta.co.th/th/number-of-passengers-of-the-mrta-project)**
  Official passenger statistics from the BTS/MRTA system used to compare and validate estimated crowd density levels.

* **[Weather API Historical Data](https://www.weatherapi.com/history/q/bangkok-2366981?loc=2366981)**
  Historical weather data used to account for external environmental factors that may influence sensor readings.

---

# 6. API Provided to Users

The API will provide processed information derived from sensor readings, including:

* Estimated crowd level (Low / Medium / High)
* Environmental sensor readings
* Time-based crowd predictions
* Sensors Required

---

# 7. Implementation Draft (One Device, 1-Minute Sampling)

To make the project executable with the current constraints, implementation will be done using one KidBright ESP32 device collecting data every 1 minute.

## 7.1 Deployment Scope

* Deploy one fixed device location at one selected BTS connector station.
* Keep placement consistent (height and orientation) to reduce measurement bias.

## 7.2 Sampling Policy

* Sampling interval: 1 minute (60 seconds)
* Expected records per day: 1,440
* Collection window target: at least 14 days

## 7.3 Data Captured Per Record

* Timestamp (ISO format)
* Device ID
* Station ID
* Temperature
* Humidity
* Sound level (raw and calibrated estimate)
* Rush-hour flag

## 7.4 Backend Flow

* KidBright ESP32 sends JSON payloads to API endpoint (`/ingest`).
* API validates ranges and stores records in database.
* API provides latest reading and crowd-level estimate endpoint.

## 7.5 Validation Strategy

* Align sensor records with official BTS/MRTA passenger statistics by matching time granularity (hour/day).
* Define Low/Medium/High crowd classes using passenger-count thresholds.
* Evaluate correlation and baseline model performance.

## 7.6 Immediate Next Milestones

* Complete 2-3 day pilot for sensor stability and missing-data checks.
* Run full 2-week collection including weekday and weekend patterns.
* Train baseline crowd-level estimator and report results.
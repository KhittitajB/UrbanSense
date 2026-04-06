import network
import ntptime
import ujson
import urequests
import utime
from machine import Pin, ADC
import dht

# =====================
# User Configuration
# =====================
WIFI_SSID = "BOONYANURAK_2G"
WIFI_PASSWORD = "Boonyanurak127"
API_URL = "http://192.168.1.45:8000/ingest"

DEVICE_ID = "kidbright-esp32-01"
STATION_ID = "BTS-XXX"
FIRMWARE_VERSION = "0.1.0-mpy"

# Pin mapping (adjust for your KidBright board)
DHT_PIN = 4
SOUND_PIN = 34

SAMPLE_INTERVAL_SECONDS = 60
TZ_OFFSET_HOURS = 7

# Simple ADC->dB estimate. Calibrate after pilot collection.
SOUND_DB_A = 0.030
SOUND_DB_B = 20.0


def connect_wifi(ssid, password, timeout_seconds=20):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    if wlan.isconnected():
        print("WiFi already connected:", wlan.ifconfig()[0])
        return wlan

    print("Connecting WiFi...")
    wlan.connect(ssid, password)

    started = utime.time()
    while not wlan.isconnected():
        if utime.time() - started > timeout_seconds:
            raise RuntimeError("WiFi connect timeout")
        utime.sleep(1)

    print("WiFi connected:", wlan.ifconfig()[0])
    return wlan


def sync_time():
    try:
        ntptime.settime()
        print("NTP time sync ok")
        return True
    except Exception as exc:
        print("NTP sync failed:", exc)
        return False


def local_timestamp_iso8601():
    # MicroPython RTC is UTC after ntptime.settime()
    now = utime.time() + (TZ_OFFSET_HOURS * 3600)
    t = utime.localtime(now)
    return "%04d-%02d-%02dT%02d:%02d:%02d+07:00" % (
        t[0], t[1], t[2], t[3], t[4], t[5]
    )


def is_rush_hour(hour24):
    return (7 <= hour24 < 9) or (16 <= hour24 < 19)


def estimate_db(raw_adc):
    return (raw_adc * SOUND_DB_A) + SOUND_DB_B


def read_sensors(dht_sensor, sound_adc):
    dht_sensor.measure()
    temperature_c = dht_sensor.temperature()
    humidity_pct = dht_sensor.humidity()
    sound_raw = sound_adc.read()
    sound_db_est = estimate_db(sound_raw)
    return temperature_c, humidity_pct, sound_raw, sound_db_est


def post_reading(payload):
    headers = {"Content-Type": "application/json"}
    response = None
    try:
        response = urequests.post(API_URL, data=ujson.dumps(payload), headers=headers)
        print("POST", response.status_code)
        print(response.text)
        if "Logged Data" in response.text:
            print("Logged payload:", payload)
    except Exception as exc:
        print("POST failed:", exc)
    finally:
        if response is not None:
            response.close()


def main():
    wlan = connect_wifi(WIFI_SSID, WIFI_PASSWORD)
    sync_time()

    dht_sensor = dht.DHT11(Pin(DHT_PIN))

    sound_adc = ADC(Pin(SOUND_PIN))
    sound_adc.atten(ADC.ATTN_11DB)
    sound_adc.width(ADC.WIDTH_12BIT)

    print("Starting loop with", SAMPLE_INTERVAL_SECONDS, "sec interval")

    while True:
        try:
            if not wlan.isconnected():
                wlan = connect_wifi(WIFI_SSID, WIFI_PASSWORD)

            temperature_c, humidity_pct, sound_raw, sound_db_est = read_sensors(dht_sensor, sound_adc)

            ts = local_timestamp_iso8601()
            hour24 = int(ts[11:13])

            payload = {
                "device_id": DEVICE_ID,
                "station_id": STATION_ID,
                "timestamp": ts,
                "temperature_c": float(temperature_c),
                "humidity_pct": float(humidity_pct),
                "sound_raw": int(sound_raw),
                "sound_db_est": float(sound_db_est),
                "is_rush_hour": bool(is_rush_hour(hour24)),
                "firmware_version": FIRMWARE_VERSION,
            }

            print("Reading:", payload)
            post_reading(payload)

        except Exception as exc:
            print("Loop error:", exc)

        utime.sleep(SAMPLE_INTERVAL_SECONDS)


main()

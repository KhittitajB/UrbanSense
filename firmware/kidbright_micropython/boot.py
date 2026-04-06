import dht
import network
import ntptime
import ujson
import urequests
import utime
from machine import ADC, Pin, time_pulse_us

# =====================
# One-file Debugger Config
# =====================
WIFI_SSID = "BOONYANURAK_2G"
WIFI_PASSWORD = "Boonyanurak127"
API_URL = "http://192.168.1.45:8000/ingest"

DEVICE_ID = "kidbright-esp32-01-debug"
STATION_ID = "BTS-XXX"

# Candidate pins to test. Put your most likely pins first.
DHT_CANDIDATE_PINS = [4, 33, 32, 27, 26, 25]
SOUND_CANDIDATE_PINS = [34, 35]

# Set DHT model you physically have.
DHT_TYPE = "DHT11"  # "DHT11" or "DHT22"

# Runtime settings
ADC_SAMPLES_PER_PIN = 10
LOOP_DELAY_SECONDS = 8


def connect_wifi(ssid, password, timeout_seconds=20):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)

    if wlan.isconnected():
        print("[WiFi] already connected:", wlan.ifconfig()[0])
        return wlan

    print("[WiFi] connecting...")
    wlan.connect(ssid, password)

    started = utime.time()
    while not wlan.isconnected():
        if utime.time() - started > timeout_seconds:
            print("[WiFi] timeout")
            return wlan
        utime.sleep(1)

    print("[WiFi] connected:", wlan.ifconfig()[0])
    return wlan


def sync_time():
    try:
        ntptime.settime()
        print("[NTP] sync ok")
        return True
    except Exception as exc:
        print("[NTP] sync failed:", exc)
        return False


def iso_ts_plus7():
    now = utime.time() + (7 * 3600)
    t = utime.localtime(now)
    return "%04d-%02d-%02dT%02d:%02d:%02d+07:00" % (
        t[0], t[1], t[2], t[3], t[4], t[5]
    )


def estimate_db(raw_adc):
    return (raw_adc * 0.030) + 20.0


def dht_handshake_probe(pin_no):
    """Low-level probe: checks whether any DHT-like response pulses arrive."""
    p = Pin(pin_no, Pin.OUT, Pin.PULL_UP)
    p.value(1)
    utime.sleep_ms(200)
    p.value(0)
    utime.sleep_ms(20)
    p.value(1)
    utime.sleep_us(40)
    p.init(Pin.IN, Pin.PULL_UP)

    low_us = time_pulse_us(p, 0, 100000)
    high_us = time_pulse_us(p, 1, 100000)
    print("[DHT probe] pin", pin_no, "low_us=", low_us, "high_us=", high_us)
    return low_us, high_us


def dht_library_probe(pin_no):
    p = Pin(pin_no, Pin.IN, Pin.PULL_UP)
    sensor = dht.DHT22(p) if DHT_TYPE == "DHT22" else dht.DHT11(p)

    for attempt in range(1, 4):
        try:
            sensor.measure()
            t = sensor.temperature()
            h = sensor.humidity()
            print("[DHT lib] pin", pin_no, "ok temp=", t, "humidity=", h)
            return True, t, h
        except Exception as exc:
            print("[DHT lib] pin", pin_no, "attempt", attempt, "failed:", exc)
            utime.sleep_ms(1200)

    return False, None, None


def scan_dht_candidates():
    print("\n=== DHT Scan ===")
    best = None
    for pin_no in DHT_CANDIDATE_PINS:
        try:
            dht_handshake_probe(pin_no)
        except Exception as exc:
            print("[DHT probe] pin", pin_no, "error:", exc)

        ok, t, h = dht_library_probe(pin_no)
        if ok and best is None:
            best = (pin_no, t, h)

    if best is None:
        print("[DHT scan] no working DHT pin found")
    else:
        print("[DHT scan] best pin:", best[0], "temp=", best[1], "humidity=", best[2])
    return best


def sample_sound_pins():
    print("\n=== Sound ADC Scan ===")
    best = None
    for pin_no in SOUND_CANDIDATE_PINS:
        try:
            adc = ADC(Pin(pin_no))
            adc.atten(ADC.ATTN_11DB)
            adc.width(ADC.WIDTH_12BIT)

            vals = []
            for _ in range(ADC_SAMPLES_PER_PIN):
                vals.append(adc.read())
                utime.sleep_ms(80)

            vmin = min(vals)
            vmax = max(vals)
            vavg = sum(vals) / len(vals)
            print("[SOUND] pin", pin_no, "min=", vmin, "max=", vmax, "avg=", vavg)

            spread = vmax - vmin
            if best is None or spread > best[1]:
                best = (pin_no, spread, int(vavg))
        except Exception as exc:
            print("[SOUND] pin", pin_no, "error:", exc)

    if best is None:
        print("[SOUND] no working ADC pin found")
    else:
        print("[SOUND] best pin:", best[0], "spread=", best[1], "avg=", best[2])
    return best


def post_api_probe(temp_c, humidity_pct, sound_raw):
    payload = {
        "device_id": DEVICE_ID,
        "station_id": STATION_ID,
        "timestamp": iso_ts_plus7(),
        "temperature_c": float(temp_c),
        "humidity_pct": float(humidity_pct),
        "sound_raw": int(sound_raw),
        "sound_db_est": float(estimate_db(sound_raw)),
        "is_rush_hour": False,
        "firmware_version": "debug-boot",
    }

    response = None
    try:
        try:
            response = urequests.post(API_URL, data=ujson.dumps(payload), headers={"Content-Type": "application/json"}, timeout=8)
        except TypeError:
            response = urequests.post(API_URL, data=ujson.dumps(payload), headers={"Content-Type": "application/json"})
        print("[API] status:", response.status_code)
        print("[API] body:", response.text)
    except Exception as exc:
        print("[API] failed:", exc)
    finally:
        if response is not None:
            response.close()


def main():
    print("\n==========================")
    print("UrbanSense One-file Debug")
    print("==========================")

    wlan = connect_wifi(WIFI_SSID, WIFI_PASSWORD)
    if wlan.isconnected():
        sync_time()
    else:
        print("[WiFi] continuing hardware-only diagnostics")

    dht_best = scan_dht_candidates()
    sound_best = sample_sound_pins()

    if wlan.isconnected() and dht_best is not None and sound_best is not None:
        print("\n=== API Probe ===")
        post_api_probe(dht_best[1], dht_best[2], sound_best[2])
    else:
        print("\n[SKIP] API probe skipped (wifi or sensor not ready)")

    print("\n[Result] Suggested pins:")
    print("DHT_PIN =", dht_best[0] if dht_best else "not found")
    print("SOUND_PIN =", sound_best[0] if sound_best else "not found")
    print("\nRe-running debugger in", LOOP_DELAY_SECONDS, "seconds...\n")


while True:
    try:
        main()
    except Exception as exc:
        print("[FATAL] debugger cycle error:", exc)
    utime.sleep(LOOP_DELAY_SECONDS)

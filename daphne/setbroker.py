# /// script
# dependencies = ["pyserial"]
# ///
"""Point DaphneFeeder at a broker over USB serial: '#', one JSON line, '$'.
Usage: setbroker.py lan|vendor   Prints only whitelisted log lines (no secrets)."""
import glob, json, re, sys, time, serial

HERE = "/Users/sam/src/pettutor-mini-backup"
d = open(f"{HERE}/2026-12-14/nvs+otadata.bin", "rb").read().decode("latin1")
cur = json.loads(re.findall(r'\{"ssid".*?\}', d)[0])
creds = {"ssid": cur["ssid"], "ssidPassword": cur["ssidPassword"]}
if sys.argv[1] == "lan":
    creds |= {"mqtt_server": "192.168.1.243", "mqtt_user": "feeder",
              "mqtt_password": open(f"{HERE}/cutover/feeder-pw").read().strip()}
else:
    creds |= {k: cur[k] for k in ("mqtt_server", "mqtt_user", "mqtt_password")}
line = json.dumps(creds, separators=(",", ":"))
assert "cmd" not in line.lower(), "payload contains cmd: would be rewritten to a feed"
assert line.startswith("{") and len(line) < 250, len(line)
print("payload bytes", len(line), flush=True)

SHOW = re.compile(r"ESP-ROM|rst:|BLE_Server|ERROR|no ssid|WiFi connected|IP Address|MQTT CONNECTED|STOPPING|FAILED, rc|Chip Name|Setting WIFI|BuzzerSensorClass\.click|FEED|[Ff]eed")
HIDE = re.compile(r"assword|SerialCommand|main_updateMQTTInfo|setupMQTTNetworking ssid|Connecting to")
NL = b"\n"


def port():
    for _ in range(60):
        p = glob.glob("/dev/cu.usbmodem*")
        if p:
            return p[0]
        time.sleep(0.5)
    sys.exit("no port")


def openp():
    s = serial.Serial()
    s.port = port(); s.baudrate = 115200; s.timeout = 0.2
    s.dtr = False; s.rts = False
    for _ in range(40):
        try:
            s.open(); return s
        except Exception:
            time.sleep(0.5)
    sys.exit("cannot open")


def watch(s, secs, until=None):
    end = time.time() + secs; buf = b""
    while time.time() < end:
        try:
            chunk = s.read(4096)
        except Exception:
            try: s.close()
            except Exception: pass
            time.sleep(1); s = openp(); continue
        buf += chunk
        while NL in buf:
            l, buf = buf.split(NL, 1)
            t = l.decode("utf-8", "replace").rstrip()
            if "Attempting MQTT connection" in t:
                host = t.split("'")[1] if "'" in t else "?"
                print("  > Attempting MQTT connection:", host, flush=True)
            elif "Writing EPROM JSON" in t or "Reading.2 EPROM JSON" in t:
                srv = "lan" if "192.168.1.243" in t else "vendor" if "idogwatch" in t else "?"
                print("  >", t.split("=")[0].strip(), "server=" + srv, flush=True)
            elif SHOW.search(t) and not HIDE.search(t):
                print("  >", t[:120], flush=True)
            if until and until in t:
                return s
    return s


s = openp()
print("== boot", flush=True); s = watch(s, 12)
print("== # (serial JSON on, reboots)", flush=True); s.write(b"#" + NL); s.flush()
s = watch(s, 15, until="MQTT CONNECTED")
print("== credentials", flush=True); s.write(line.encode() + NL); s.flush()
s = watch(s, 12)
print("== $ (serial JSON off, reboots)", flush=True); s.write(b"$" + NL); s.flush()
s = watch(s, 40, until="MQTT CONNECTED")
s.close()

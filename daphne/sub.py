# /// script
# dependencies = ["paho-mqtt>=2"]
# ///
import paho.mqtt.client as m, time, sys, re
D="/Users/sam/src/pettutor-mini-backup/cutover/"
c=m.Client(m.CallbackAPIVersion.VERSION2); c.username_pw_set("homeassistant",open(D+"ha-pw").read().strip())
def on_msg(cl,u,msg):
    t=msg.payload.decode("utf-8","replace")
    t=re.sub(r"(assword\W+)[^,\x27\"}]+",r"\1***",t)
    print(time.strftime("%H:%M:%S"),msg.topic,t[:200],flush=True)
c.on_message=on_msg
c.on_connect=lambda cl,u,f,rc,p=None: (print("sub connected rc",rc,flush=True), cl.subscribe("usersP/#"))
c.connect("192.168.1.243",1883,30); c.loop_start(); time.sleep(float(sys.argv[1])); c.loop_stop()

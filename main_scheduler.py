# main_scheduler.py - Tie everything: scheduler, model, pid, can_publisher
import time
from scheduler import Scheduler, PeriodicTask
from model import Vehicle, PID
from can_publisher import CANPublisher

# create components
vehicle = Vehicle()
pid = PID(kp=0.02, ki=0.001, kd=0.0005)
can_pub = CANPublisher(dbc_path='vehicle.dbc')

# shared state
shared = {
    "target_speed_kph": 80.0,
    "throttle": 0.0,
    "last_speed_kph": 0.0,
    "fault": None
}

def sensor_task():
    # sensors read vehicle state
    # convert mps to kph
    spd = vehicle.speed_kph()
    shared["last_speed_kph"] = round(spd, 2)
    # basic check for overtemp simulated by rpm (not using engine temp model here)
    # we don't simulate engine temp in model; keep placeholder
    # print("[SENSOR] speed:", shared['last_speed_kph'])

def control_task():
    # PID computes throttle to reach target speed
    error = shared["target_speed_kph"] - shared["last_speed_kph"]
    dt = 0.02  # control period assumed 20ms
    throttle = pid.step(error, dt)
    shared["throttle"] = throttle
    # step vehicle with throttle and dt
    vehicle.step(throttle, dt)
    # update speed again
    shared["last_speed_kph"] = round(vehicle.speed_kph(), 2)
    # print("[CONTROL] throttle", throttle, "speed", shared['last_speed_kph'])

def diag_task():
    # basic diagnostic: if speed below expected for a long time, set a fake fault
    if shared["last_speed_kph"] < 1.0 and shared["target_speed_kph"] > 1.0:
        # possible stall -> no fault for now
        pass

def can_tx_task():
    # publish DBC signals
    sigs = {
        'Speed_kph': max(0.0, shared['last_speed_kph']),
        'RPM': int(shared['last_speed_kph'] * 30 + 800),
        'EngineTemp': 85,  # static placeholder
        'Brake': 0,
        'Fault': 1 if shared.get('fault') else 0
    }
    can_pub.publish(sigs)

if __name__ == "__main__":
    sched = Scheduler()
    # periods in seconds, lower period = higher frequency
    sched.add_task(PeriodicTask('sensor', 0.02, 1, sensor_task))   # 20 ms
    sched.add_task(PeriodicTask('control', 0.02, 0, control_task))  # 20 ms (higher priority)
    sched.add_task(PeriodicTask('diag', 0.1, 2, diag_task))       # 100 ms
    sched.add_task(PeriodicTask('can_tx', 0.05, 3, can_tx_task))  # 50 ms
    print("Starting scheduler... (CTRL-C to stop)")
    try:
        sched.run_forever()
    except KeyboardInterrupt:
        print("Exiting main scheduler")

# run_all.py - queue-backed runner that creates one shared virtual CAN bus,
# starts scheduler in a thread, forwarder read-loop in a thread, and runs the websocket server on the main asyncio loop.

import threading
import asyncio
import time
import queue
from can.interface import Bus

from scheduler import Scheduler, PeriodicTask
from model import Vehicle, PID
from can_publisher import CANPublisher
from bus_forwarder import CANForwarder

# create a single virtual bus instance (use 'interface' parameter)
bus = Bus(interface='virtual', channel='vcan0', bitrate=500000)

# create the main asyncio loop BEFORE starting threads
main_loop = asyncio.new_event_loop()
asyncio.set_event_loop(main_loop)

# create a thread-safe queue for message passing
can_queue = queue.Queue()

# create publisher and forwarder (both share the same bus and queue)
can_pub = CANPublisher(bus=bus, can_queue=can_queue, dbc_path='vehicle.dbc')
forwarder = CANForwarder(bus=bus, can_queue=can_queue, dbc_path='vehicle.dbc', loop=main_loop)

# start forwarder read loop in a separate thread (reads from queue and schedules websocket sends)
t_forward = threading.Thread(target=forwarder.run_forward_loop, daemon=True)
t_forward.start()
print("Forwarder thread started:", t_forward.is_alive())

# schedule websocket server on the main loop
ws_task = main_loop.create_task(forwarder.start_ws())

# Create vehicle model, PID and scheduler tasks
vehicle = Vehicle()
pid = PID(kp=0.02, ki=0.001, kd=0.0005)
shared = {"target_speed_kph": 80.0, "throttle": 0.0, "last_speed_kph": 0.0, "fault": None}

def sensor_task():
    shared['last_speed_kph'] = round(vehicle.speed_kph(), 2)

def control_task():
    # PID control step (20 ms assumed)
    error = shared["target_speed_kph"] - shared["last_speed_kph"]
    dt = 0.02
    throttle = pid.step(error, dt)
    shared['throttle'] = throttle
    vehicle.step(throttle, dt)
    shared['last_speed_kph'] = round(vehicle.speed_kph(), 2)

def can_tx_task():
    sigs = {
        'Speed_kph': max(0.0, shared['last_speed_kph']),
        'RPM': int(shared['last_speed_kph'] * 30 + 800),
        'EngineTemp': 85,
        'Brake': 0,
        'Fault': 1 if shared.get('fault') else 0
    }
    can_pub.publish(sigs)

# create and start scheduler in its own thread
sched = Scheduler()
sched.add_task(PeriodicTask('sensor', 0.02, 1, sensor_task))   # 20 ms
sched.add_task(PeriodicTask('control', 0.02, 0, control_task)) # 20 ms, higher priority
sched.add_task(PeriodicTask('can_tx', 0.05, 2, can_tx_task))   # 50 ms

sched_thread = threading.Thread(target=sched.run_forever, daemon=True)
sched_thread.start()
print("Scheduler thread started:", sched_thread.is_alive())

# Run the asyncio loop (this will run the websocket server)
try:
    print("run_all.py: running main_loop (websocket server) now")
    main_loop.run_forever()
except KeyboardInterrupt:
    print("Shutting down")

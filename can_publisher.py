# can_publisher.py
import cantools
import can
import time

class CANPublisher:
    def __init__(self, bus, can_queue, dbc_path='vehicle.dbc'):
        if bus is None:
            raise ValueError("CANPublisher requires a shared 'bus' argument")
        self.bus = bus
        self.db = cantools.database.load_file(dbc_path)
        self.msg = self.db.get_message_by_name('VEH_STATUS')
        self.queue = can_queue   # queue.Queue() passed in from run_all

    def publish(self, signal_dict):
        data = self.msg.encode(signal_dict)
        arbitration_id = self.msg.frame_id
        msg = can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=False)
        try:
            self.bus.send(msg)
            # place a lightweight transport object on the queue for forwarder
            try:
                self.queue.put_nowait((arbitration_id, bytes(data)))
            except Exception:
                pass
            # debug print
            print(f"[CAN PUBLISH] id=0x{arbitration_id:X} raw={list(msg.data)} signals={signal_dict}")
        except Exception as e:
            print("CAN send error:", e)

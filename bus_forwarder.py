# bus_forwarder.py -- queue-backed forwarder that decodes DBC and forwards JSON to WebSocket
import asyncio
import cantools
import json
import time
import threading
from websockets import serve

DB_PATH = 'vehicle.dbc'
WS_PORT = 8765

class CANForwarder:
    def __init__(self, bus, can_queue, dbc_path=DB_PATH, loop=None):
        if bus is None:
            raise ValueError("CANForwarder requires a shared 'bus' argument")
        self.db = cantools.database.load_file(dbc_path)
        self.bus = bus
        self.queue = can_queue    # queue.Queue instance for receiving messages
        self.msg_map = {m.frame_id: m for m in self.db.messages}
        self.clients = set()
        self.loop = loop  # main asyncio loop
        self.lock = threading.Lock()

    async def ws_handler(self, websocket):
        with self.lock:
            self.clients.add(websocket)
        print("WS client connected:", len(self.clients))
        try:
            await websocket.wait_closed()
        finally:
            with self.lock:
                if websocket in self.clients:
                    self.clients.remove(websocket)
            print("WS client disconnected:", len(self.clients))

    async def start_ws(self):
        print(f"Starting WebSocket forwarder ws://localhost:{WS_PORT}")
        async with serve(self.ws_handler, "0.0.0.0", WS_PORT):
            await asyncio.Future()  # run forever

    def process_message_tuple(self, arb_id, data_bytes):
        # decode using cantools if known frame
        frame_id = arb_id
        if frame_id in self.msg_map:
            try:
                decoded = self.msg_map[frame_id].decode(data_bytes)
            except Exception:
                decoded = {"raw": list(data_bytes)}
        else:
            decoded = {"raw": list(data_bytes)}

        payload = {
            "can_id": frame_id,
            "timestamp": int(time.time()*1000),
            "data": decoded
        }
        # debug print
        print(f"[BUS FORWARDER] queued recv id=0x{frame_id:X} decoded={decoded}")

        # send to WS clients via main loop
        with self.lock:
            clients_copy = list(self.clients)
        if not clients_copy:
            return payload

        data_txt = json.dumps(payload)
        for ws in clients_copy:
            try:
                asyncio.run_coroutine_threadsafe(ws.send(data_txt), self.loop)
            except Exception as e:
                print("Failed to schedule send to WS client:", e)
        return payload

    def run_forward_loop(self):
        import queue
        try:
            print("Forwarder loop starting (thread).")
            while True:
                try:
                    # wait up to 0.1s for message; continue if none
                    arb_id, data_bytes = self.queue.get(timeout=0.1)
                    self.process_message_tuple(arb_id, data_bytes)
                except queue.Empty:
                    # no message this tick
                    continue
        except KeyboardInterrupt:
            print("Forwarder stopped")
        except Exception as e:
            print("Forwarder exception:", e)

import socket
import threading

HOST = "127.0.0.1"
PORT = 3333
BUFFER_SIZE = 1024

class State:
    def __init__(self):
        self.data = {}
        self.lock = threading.Lock()

    def add(self, key, value):
        with self.lock:
            self.data[key] = value
   

    def get(self, key):
        with self.lock:
            return self.data.get(key)  

    def remove(self, key):
        with self.lock:
            if key in self.data:
                return self.data.pop(key)
            return None

    def list_all(self):
        with self.lock:
            if not self.data:
                return ""
            return ",".join(f"{key}={value}" for key, value in self.data.items())

    def count(self):
        with self.lock:
            return len(self.data)

    def clear(self):
        with self.lock:
            self.data.clear()

    def update(self, key, value):
        with self.lock:
            if key in self.data:
                self.data[key] = value
                return True
            return False

    def pop(self, key):
        with self.lock:
            return self.data.pop(key, None)


state = State()
shutdown_event = threading.Event()

def process_command(command):
    parts = command.strip().split()
    if not parts:
        return "Invalid command format"

    cmd = parts[0].lower()


    if cmd == "add":
        if len(parts) < 3:
            return "Invalid command format"
        key = parts[1]
        value = ' '.join(parts[2:])
        state.add(key, value)
        return "OK - record added"

    
    if cmd == "get":
        if len(parts) != 2:
            return "Invalid command format"
        key = parts[1]
        val = state.get(key)
        if val is None:
            return "ERROR invalid key"
        return f"{val}"

  


    if cmd == "remove":
        if len(parts) != 2:
            return "Invalid command format"
        key = parts[1]
        val = state.remove(key)
        if val is None:
            return "ERROR invalid key"
        return f"OK {val} deleted"

   
    if cmd == "list":
        if len(parts) != 1:
            return "Invalid command format"
        listing = state.list_all()
        return f"DATA|{listing}"

   
    if cmd == "count":
        if len(parts) != 1:
            return "Invalid command format"
        return f" {state.count()}"


    if cmd == "clear":
        if len(parts) != 1:
            return "Invalid command format"
        state.clear()
        return "all data deleted"

   
    if cmd == "update":
        if len(parts) < 3:
            return "Invalid command format"
        key = parts[1]
        value = ' '.join(parts[2:])
        ok = state.update(key, value)
        if ok:
            return "Data updated"
        return "ERROR invalid key"


    if cmd == "pop":
        if len(parts) != 2:
            return "Invalid command format"
        key = parts[1]
        val = state.pop(key)
        if val is None:
            return "ERROR invalid key"
        return f" {val}"

  
    if cmd == "quit":
        return "OK se inchide"

    return "Invalid command"

def send_prefixed(sock, message):
    try:
        if message is None:
            message = ""
        payload = f"{len(str(message))} {message}".encode('utf-8')
        sock.sendall(payload)
    except Exception:
        pass

def handle_client(client_socket):
    with client_socket:
        while True:
            try:
                data = client_socket.recv(BUFFER_SIZE)
                if not data:
                    break

                command = data.decode('utf-8').strip()
                if not command:
                    send_prefixed(client_socket, "Invalid command format")
                    continue

               
                if command.split()[0].lower() == "quit":
                    resp = process_command(command)
                    send_prefixed(client_socket, resp)
                    shutdown_event.set()
                    break

                response = process_command(command)
                send_prefixed(client_socket, response)

            except Exception as e:
                try:
                    send_prefixed(client_socket, "Internal server error")
                except Exception:
                    pass
                break

def start_server():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server_socket:
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server_socket.bind((HOST, PORT))
        server_socket.listen()
        server_socket.settimeout(1.0)
        print(f"[SERVER] Listening on {HOST}:{PORT}")

        try:
            while not shutdown_event.is_set():
                try:
                    client_socket, addr = server_socket.accept()
                except socket.timeout:
                    continue
                print(f"[SERVER] Connection from {addr}")
                threading.Thread(target=handle_client, args=(client_socket,), daemon=True).start()
        except KeyboardInterrupt:
            print("[SERVER] KeyboardInterrupt - shutting down")
        finally:
            shutdown_event.set()
            print("[SERVER] Server shutting down")

if __name__ == "__main__":
    start_server()

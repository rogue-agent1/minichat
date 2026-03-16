#!/usr/bin/env python3
"""minichat - Terminal chat server and client. Tool #100! 🎉"""
import socket, threading, argparse, sys, time, json

class ChatServer:
    def __init__(self, host, port):
        self.clients = {}
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((host, port))
        self.sock.listen(5)
        self.lock = threading.Lock()
    
    def broadcast(self, msg, exclude=None):
        with self.lock:
            for name, conn in list(self.clients.items()):
                if name != exclude:
                    try: conn.sendall((msg + '\n').encode())
                    except: del self.clients[name]
    
    def handle(self, conn, addr):
        try:
            conn.sendall(b'Name: ')
            name = conn.recv(1024).decode().strip()
            if not name: name = f"anon-{addr[1]}"
            with self.lock: self.clients[name] = conn
            self.broadcast(f"[{time.strftime('%H:%M')}] ** {name} joined **")
            print(f"+ {name} ({addr[0]})")
            while True:
                data = conn.recv(4096)
                if not data: break
                msg = data.decode().strip()
                if msg == '/quit': break
                elif msg == '/who':
                    with self.lock:
                        conn.sendall(f"Online: {', '.join(self.clients.keys())}\n".encode())
                else:
                    self.broadcast(f"[{time.strftime('%H:%M')}] {name}: {msg}", exclude=name)
        except: pass
        with self.lock: self.clients.pop(name, None)
        self.broadcast(f"[{time.strftime('%H:%M')}] ** {name} left **")
        print(f"- {name}")
        conn.close()
    
    def run(self):
        print(f"Chat server on {self.sock.getsockname()}")
        while True:
            conn, addr = self.sock.accept()
            threading.Thread(target=self.handle, args=(conn, addr), daemon=True).start()

class ChatClient:
    def __init__(self, host, port):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((host, port))
    
    def recv_loop(self):
        try:
            while True:
                data = self.sock.recv(4096)
                if not data: break
                sys.stdout.write(data.decode())
                sys.stdout.flush()
        except: pass
        print("\nDisconnected.")
        sys.exit(0)
    
    def run(self):
        threading.Thread(target=self.recv_loop, daemon=True).start()
        try:
            while True:
                msg = input()
                if msg == '/quit':
                    self.sock.sendall(b'/quit')
                    break
                self.sock.sendall((msg + '\n').encode())
        except (KeyboardInterrupt, EOFError):
            pass
        self.sock.close()

def main():
    p = argparse.ArgumentParser(description='Terminal chat (server/client)')
    sub = p.add_subparsers(dest='cmd')
    
    srv = sub.add_parser('server', help='Start chat server')
    srv.add_argument('-p', '--port', type=int, default=5555)
    srv.add_argument('-b', '--bind', default='0.0.0.0')
    
    cli = sub.add_parser('client', help='Connect to chat')
    cli.add_argument('host', nargs='?', default='localhost')
    cli.add_argument('-p', '--port', type=int, default=5555)
    
    args = p.parse_args()
    if not args.cmd: p.print_help(); return
    
    if args.cmd == 'server':
        ChatServer(args.bind, args.port).run()
    elif args.cmd == 'client':
        ChatClient(args.host, args.port).run()

if __name__ == '__main__':
    main()

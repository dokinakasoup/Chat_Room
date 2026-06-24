import socket
import threading
import json
import select
import struct
import sys
from chatui.chatui import init_windows, read_command, print_message, end_windows


def recieve_bytes(sock, bytes):
    buffer = b""
    while len(buffer) < bytes:
        chunk = sock.recv(bytes - len(buffer))
        if len(chunk) == 0:
            return b""

        buffer += chunk
    return buffer


def runner(socket):
    while True:
        header = recieve_bytes(socket, 4)
        length = struct.unpack(">I", header)[0]
        bytes = recieve_bytes(socket, length)
        json_string = bytes.decode("utf-8")
        data = json.loads(json_string)

        if data["type"] == "chat":
            print_message(f"{data["nick"]}: {data["message"]}")
        elif data["type"] == "join":
            print_message(f"*** {data["nick"]} has joined the chat")
        elif data["type"] == "leave":
            print_message(f"*** {data["nick"]} has left the chat")
        elif data["type"] == "private_chat":
            print_message(f"DM from {data["sender"]}: {data['message']}")
        elif data["type"] == "error_chat":
            print_message(f"{data["recv"]} has left the chat")


nick = sys.argv[1]
dest = sys.argv[2]
port = int(sys.argv[3])

s = socket.socket()

s.connect((dest, port))

hello_packet = {"type": "hello", "nick": f"{nick}"}

hello_json = json.dumps(hello_packet).encode("utf-8")
header = struct.pack(">I", len(hello_json))

s.sendall(header + hello_json)


init_windows()


t = threading.Thread(target=runner, daemon=True, args=(s,))
t.start()


while True:
    try:
        command = read_command(f"{nick}> ")
    except:
        break

    if command == "quit":
        # quit_packet = {
        #     "type" : "quit",
        #     "nick" : f"{nick}"
        # }
        # quit_json = json.dumps(quit_packet).encode("utf-8")
        # header = struct.pack(">I", len(quit_json))
        # s.sendall(header + quit_json)
        s.close()
        break

    elif command[0:8] == "\message":

        parsed_message = command.split()

        recv = parsed_message[1]
        message = " ".join(parsed_message[2:])

        private_packet = {
            "type": "private_chat",
            "nick": f"{nick}",
            "recv": f"{recv}",
            "message": f"{message}",
        }
        private_json = json.dumps(private_packet).encode("utf-8")
        header = struct.pack(">I", len(private_json))
        s.sendall(header + private_json)

        continue
    else:
        chat_packet = {"type": "chat", "nick": f"{nick}", "message": f"{command}"}
        chat_json = json.dumps(chat_packet).encode("utf-8")
        header = struct.pack(">I", len(chat_json))

        s.sendall(header + chat_json)

    # print_message(f">>> {command}")

end_windows()

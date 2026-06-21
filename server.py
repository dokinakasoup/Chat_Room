import sys
import socket
import select
import json
import struct


def recieve_bytes(sock, bytes):
    buffer = b""
    while len(buffer) < bytes:
        chunk = sock.recv(bytes - len(buffer))
        if len(chunk) == 0:
            return b""
        buffer += chunk
    return buffer


def run_server(port):

    accepter_socket = socket.socket()

    accepter_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    accepter_socket.bind(("", port))
    accepter_socket.listen()
    read_set = {accepter_socket}
    client_dict = {}
    socket_dict = {}

    while True:
        ready_to_read, _, _ = select.select(read_set, {}, {})

        for s in ready_to_read:
            if s is accepter_socket:
                new_connection, addr = s.accept()
                print(f"{addr}: connected")

                read_set.add(new_connection)

            else:
                header = recieve_bytes(s, 4)
                if len(header) == 0:
                    read_set.remove(s)
                    print(f"{s.getpeername()}: disconnected")
                    leave_packet = {"type": "leave", "nick": client_dict[s]}
                    socket_dict.pop(client_dict[s])
                    client_dict.pop(s)
                    socket_dict.pop()
                    leave_json = json.dumps(leave_packet).encode("utf-8")
                    header = struct.pack(">I", len(leave_json))
                    for i in read_set:
                        if i is not accepter_socket:
                            i.sendall(header + leave_json)
                    s.close()
                else:
                    length = struct.unpack(">I", header)[0]
                    bytes = recieve_bytes(s, length)
                    json_string = bytes.decode("utf-8")
                    data = json.loads(json_string)

                    if data["type"] == "hello":
                        client_dict[s] = data["nick"]
                        socket_dict[data["nick"]] = s
                        join_packet = {"type": "join", "nick": f"{data["nick"]}"}
                        join_json = json.dumps(join_packet).encode("utf-8")
                        header = struct.pack(">I", len(join_json))
                        for i in read_set:
                            if i is not accepter_socket:
                                i.sendall(header + join_json)
                    elif data["type"] == "chat":
                        chat_packet = {
                            "type": "chat",
                            "nick": f"{data["nick"]}",
                            "message": f"{data["message"]}",
                        }
                        chat_json = json.dumps(chat_packet).encode("utf-8")
                        header = struct.pack(">I", len(chat_json))
                        for i in read_set:
                            if i is not accepter_socket:
                                i.sendall(header + chat_json)
                    elif data["type"] == "private_chat":

                        if data["recv"] in socket_dict:
                            chat_packet = {
                                "type": "private_chat",
                                "sender": f"{data["nick"]}",
                                "message": f"{data["message"]}",
                            }
                            chat_json = json.dumps(chat_packet).encode("utf-8")
                            header = struct.pack(">I", len(chat_json))
                            socket_dict[data["recv"]].sendall(header + chat_json)
                        else:
                            chat_packet = {
                                "type": "error_chat",
                                "recv": f"{data["recv"]}",
                            }
                            chat_json = json.dumps(chat_packet).encode("utf-8")
                            header = struct.pack(">I", len(chat_json))
                            socket_dict[data["nick"]].sendall(header + chat_json)

                # if not data:

                # else if


def main(argv):
    try:
        port = int(argv[1])
    except:
        print("run correctly")
        return 1

    run_server(port)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

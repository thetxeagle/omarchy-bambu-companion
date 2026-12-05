import time


def field(value):
    raw = value.encode()
    return len(raw).to_bytes(2, 'big') + raw


def send(conn, header, body):
    size = len(body)
    length = bytearray()
    while size >= 128:
        length.append((size % 128) | 128)
        size //= 128
    length.append(size)
    conn.sendall(bytes([header]) + length + body)


def packet(conn, deadline):
    def read_exact(size):
        data = bytearray()
        while len(data) < size:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('waiting for MQTT data')
            conn.settimeout(remaining)
            chunk = conn.recv(size - len(data))
            if not chunk:
                raise ValueError('printer closed the connection')
            data.extend(chunk)
        return bytes(data)

    header = read_exact(1)[0]
    size = 0
    for shift in range(0, 28, 7):
        digit = read_exact(1)[0]
        size += (digit & 127) << shift
        if not digit & 128:
            if size > 1_048_576:
                raise ValueError('MQTT message exceeds size limit')
            return header, read_exact(size)
    raise ValueError('invalid MQTT packet length')

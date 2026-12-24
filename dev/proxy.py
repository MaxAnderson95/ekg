"""A small proxy for trying what a real network does to ekg.

  dev/proxy.py LISTEN_PORT                      an HTTP CONNECT proxy (HTTPS_PROXY=http://127.0.0.1:PORT)
  dev/proxy.py LISTEN_PORT HOST:PORT [MS]       a plain tunnel to HOST:PORT that delays each direction by MS
"""
import asyncio, sys

port = int(sys.argv[1])
target = sys.argv[2].rsplit(":", 1) if len(sys.argv) > 2 else None
delay = float(sys.argv[3]) / 1000 if len(sys.argv) > 3 else 0


async def pipe(reader, writer):
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()

    async def write():
        while True:
            due, data = await queue.get()
            await asyncio.sleep(max(0, due - loop.time()))
            if not data:
                writer.close()
                return
            writer.write(data)
            await writer.drain()

    task = asyncio.create_task(write())
    try:
        while data := await reader.read(65536):
            queue.put_nowait((loop.time() + delay, data))
    except OSError:
        pass
    queue.put_nowait((0, b""))
    await task


async def serve(reader, writer):
    host = target
    if not host:
        head = await reader.readuntil(b"\r\n\r\n")
        print(head.decode().splitlines()[0], flush=True)
        host = head.split()[1].decode().rsplit(":", 1)
    up_reader, up_writer = await asyncio.open_connection(host[0], int(host[1]))
    if not target:
        writer.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
    await asyncio.gather(pipe(reader, up_writer), pipe(up_reader, writer), return_exceptions=True)


async def main():
    async with await asyncio.start_server(serve, "127.0.0.1", port) as server:
        await server.serve_forever()


asyncio.run(main())

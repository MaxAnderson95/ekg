"""Time from exec until text matching PATTERN is on the screen, over RUNS launches, quitting each
time the way a user does. Usage: first_paint.py PATTERN RUNS PROGRAM [ARGS...]"""
import fcntl, os, pty, re, select, struct, sys, termios, time

pattern, runs, argv = re.compile(sys.argv[1].encode()), int(sys.argv[2]), sys.argv[3:]
times = []
for _ in range(runs):
    # Closed by exec, so that what Python takes to fork, a tenth of a second on a Mac, is not counted.
    started, starting = os.pipe()
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.update(TERM="xterm-256color", COLORTERM="truecolor")
        time.sleep(0.02)
        os.execvp(argv[0], argv)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 160, 0, 0))
    os.close(starting)
    os.read(started, 1)
    os.close(started)
    start = time.time()
    seen, found = b"", None
    while time.time() - start < 30 and not found:
        if select.select([fd], [], [], 0.5)[0]:
            seen += os.read(fd, 1 << 16)
            found = pattern.search(seen)
    times.append(round((time.time() - start) * 1000))
    until = time.time() + 2.5
    while time.time() < until:
        if select.select([fd], [], [], 0.1)[0]:
            os.read(fd, 1 << 16)
    os.write(fd, b":q\r" if "k9s" not in argv[0] else b"\x03")
    try:
        while os.read(fd, 1 << 16):
            pass
    except OSError:
        pass
    os.waitpid(pid, 0)
print(argv[0], times, "ms")

"""Time from typing a command until text matching AFTER is on the screen, over RUNS launches, three
seconds after BEFORE showed. Also prints the resident memory by then.
Usage: switch.py BEFORE COMMAND AFTER RUNS PROGRAM [ARGS...]"""
import fcntl, os, pty, re, select, signal, struct, subprocess, sys, termios, time

before, command, after = re.compile(sys.argv[1].encode()), sys.argv[2].encode(), re.compile(sys.argv[3].encode())
runs, argv = int(sys.argv[4]), sys.argv[5:]


def until(fd, pattern, limit):
    seen, end = b"", time.time() + limit
    while time.time() < end:
        if select.select([fd], [], [], 0.05)[0]:
            seen += os.read(fd, 65536)
            if pattern.search(seen):
                return True
    return False


times, memory = [], []
for _ in range(runs):
    pid, fd = pty.fork()
    if pid == 0:
        os.environ.update(TERM="xterm-256color", COLORTERM="truecolor")
        time.sleep(0.02)
        os.execvp(argv[0], argv)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 160, 0, 0))
    until(fd, before, 30)
    until(fd, re.compile(b"(?!)"), 3)
    for letter in b":" + command:
        os.write(fd, bytes([letter]))
        until(fd, re.compile(b"(?!)"), 0.06)
    start = time.time()
    os.write(fd, b"\r")
    if until(fd, after, 20):
        times.append((time.time() - start) * 1000)
    memory.append(int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(pid)])) / 1024)
    os.kill(pid, signal.SIGKILL)
    os.waitpid(pid, 0)
print("ms:", " ".join(f"{t:.0f}" for t in sorted(times)), " MiB:", " ".join(f"{m:.0f}" for m in memory))

"""Turns `tmux capture-pane -e -p` text on stdin into a PNG: shot.py OUT.png COLS ROWS < TEXT"""
import html, os, re, shutil, subprocess, sys, tempfile, unicodedata

out, cols, rows = os.path.abspath(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
# LIGHT=1 shows a terminal with a light ground.
FG, BG = ("#1f2430", "#ffffff") if os.environ.get("LIGHT") else ("#d1d5db", "#0f1218")
BASIC = ["#1f2430", "#f87171", "#6ee7a8", "#fbcb5c", "#7db4ff", "#d787ff", "#5fd7d7", "#d1d5db"]


def color(codes):
    if codes[0] == 2:
        return "#%02x%02x%02x" % tuple(codes[1:4]), codes[4:]
    n = codes[1]
    if n < 16:
        return BASIC[n % 8], codes[2:]
    if n > 231:
        v = 8 + (n - 232) * 10
        return "#%02x%02x%02x" % (v, v, v), codes[2:]
    n -= 16
    level = [0, 95, 135, 175, 215, 255]
    return "#%02x%02x%02x" % (level[n // 36], level[n // 6 % 6], level[n % 6]), codes[2:]


# What terminals draw themselves, or take from another font when theirs lacks it, we draw too.
# Wide characters get the two columns they have in a terminal, whatever font they come from.
DRAWN = re.compile("[╭╮╰╯▌▐│✓\u1100-\u115f\u2e80-\ua4cf\uac00-\ud7a3\uf900-\ufaff\ufe30-\ufe6f\uff00-\uff60\U0001f300-\U0001faff]")
PLAIN = {
    "▌": "left:0;top:0;height:100%;background:currentColor", "▐": "right:0;top:0;height:100%;background:currentColor", "│": "left:0;top:0;height:100%;border-right:1px solid",
    "✓": "left:18%;top:30%;width:30%;height:35%;border-right:1.5px solid;border-bottom:1.5px solid;transform:rotate(42deg)",
}


def draw(found):
    if unicodedata.east_asian_width(found[0]) in "WF":
        return f'<i style="width:2ch">{found[0]}</i>'
    if found[0] in PLAIN:
        return f'<i><u style="{PLAIN[found[0]]}"></u></i>'
    x, y = {"╭": ("left", "top"), "╮": ("right", "top"), "╰": ("left", "bottom"), "╯": ("right", "bottom")}[found[0]]
    far = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}
    return f'<i><u style="{far[x]}:0;{far[y]}:0;border-{x}:1px solid;border-{y}:1px solid;border-{y}-{x}-radius:7px"></u></i>'


fg, bg, bold, line, flip, body = FG, BG, False, False, False, []
for part in re.split(r"(\x1b\[[0-9;]*m)", sys.stdin.read()):
    if not part.startswith("\x1b"):
        a, b = (bg, fg) if flip else (fg, bg)
        body.append(f'<span style="color:{a};background:{b};font-weight:{700 if bold else 400};text-decoration:{'underline' if line else 'none'}">{DRAWN.sub(draw, html.escape(part))}</span>' if part else "")
        continue
    codes = [int(c or 0) for c in part[2:-1].split(";")]
    while codes:
        c, codes = codes[0], codes[1:]
        if c == 0:
            fg, bg, bold, line, flip = FG, BG, False, False, False
        elif c == 1:
            bold = True
        elif c == 22:
            bold = False
        elif c in (4, 24):
            line = c == 4
        elif c in (7, 27):
            flip = c == 7
        elif c in (38, 48):
            value, codes = color(codes)
            fg, bg = (value, bg) if c == 38 else (fg, value)
        elif c == 39:
            fg = FG
        elif c == 49:
            bg = BG
        elif 30 <= c <= 37:
            fg = BASIC[c - 30]
        elif 40 <= c <= 47:
            bg = BASIC[c - 40]
        elif 90 <= c <= 97:
            fg = BASIC[c - 90]

page = f"""<meta charset=utf8><style>body{{margin:0;background:{BG};padding:14px}}
span{{padding:1.5px 0}}i{{display:inline-block;position:relative;width:1ch;height:20px;vertical-align:top}}u{{position:absolute;text-decoration:none;width:50%;height:50%;box-sizing:border-box}}pre{{margin:0;font:15px/20px 'JetBrains Mono',Menlo,'DejaVu Sans Mono','Liberation Mono',monospace;color:{FG}}}</style><pre>{''.join(body)}</pre>"""
chrome = shutil.which("google-chrome") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
with tempfile.TemporaryDirectory() as folder:
    path = f"{folder}/page.html"
    open(path, "w").write(page)
    subprocess.run([chrome, "--headless=new", "--no-sandbox", "--disable-gpu", f"--user-data-dir={folder}/profile", "--force-device-scale-factor=1.5",
                    f"--window-size={cols * 9 + 34},{rows * 20 + 28}", f"--screenshot={out}", f"file://{path}"], check=True, capture_output=True)

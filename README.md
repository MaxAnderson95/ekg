> [!WARNING]
> This project is a work in progress. It is still being built and is not ready for use.

# ekg

A Kubernetes terminal UI for people who know [K9s](https://k9scli.io) and wish it were faster. It has the same keys and the same commands, and it reads your K9s settings. It is written from scratch in [Blood](https://github.com/anomalyco/blood), shares no code with K9s, and is not affiliated with it.

![Pods in every namespace: failing ones in red, those not ready in yellow, finished ones in grey, everything else plain, and the name of the cluster at the top right](dev/screen.png)

## How fast

Measured on December 24, 2026 against K9s v0.60.0, on a Xeon Gold 6126 running Linux and a [kind](https://kind.sigs.k8s.io) cluster with about 4,900 pods, showing all of them. Medians of five runs; "far away" adds 120 ms to every round trip.

| | ekg | K9s |
|---|---|---|
| Launch to the first rows | 44 ms | 2,780 ms |
| The same, far away | 287 ms | 4,361 ms |
| Launch again, to the rows of last time | 17 ms | 2,780 ms |
| `:svc` and Enter, to its rows | 1 ms | 315 ms |
| The same, far away | 36 ms | 436 ms |
| Pressing `j`, to the screen changing | 0.5 ms | 6.8 ms |
| Memory | 21 MiB | 425 MiB |

Switching is that quick because ekg asks for a kind's list as soon as you have typed its name, before you press Enter (here, 60 ms a letter). It keeps the lists you visited live, borrows rows it already has when you go into something, and fetches the object under a resting cursor so that its YAML is there when you ask. The scripts are in `dev/`: `first_paint.py`, `switch.py` and `latency.py`.

## Requirements

- Linux or Windows on x86-64 with AVX2, or macOS 27 or later on Apple silicon
- A terminal with 256 colours or more; on Windows, Windows Terminal
- `kubectl` on the `PATH` for shells, attaching, editing, copying files and port-forwards
- `helm` on the `PATH` to roll back or uninstall a release (looking at releases does not need it)

## Install

Each [release](https://github.com/MaxAnderson95/ekg/releases) has one program for each system, with everything it needs inside, and `SHA256SUMS`. Unpack it and put `ekg` in a folder on your `PATH`.

To build it yourself, take the Blood toolchain named in `package.blood`, and on Linux `musl-tools` as well. `dev/openssl.sh` builds the OpenSSL that goes into the program, once. `dev/release.sh` leaves the program in `build/`:

```sh
blood pkg fetch
dev/openssl.sh
dev/release.sh
install build/ekg ~/.local/bin/
```

On Windows, run them in Git Bash from a Visual Studio x64 prompt, with LLVM and NASM installed.

## Use

```sh
ekg                        # the context, namespace and view K9s last left you in
ekg -n shop -c deploy      # deployments in one namespace
ekg --context prod --readonly
ekg info                   # where settings are read from, and what is wrong with them
ekg completion zsh         # also bash and fish
```

When the kubeconfig sets no current context, or one that does not exist, ekg starts on the list of contexts and goes on once you pick one. It never changes the current context in the file.

`c` copies. On a Mac it goes to the clipboard through `pbcopy`. On Linux and Windows, and over SSH, ekg asks the terminal to do it (OSC 52), which a tmux with its usual settings does not pass on.

Press `?` on any page for the keys that work there. The ones to start with:

| Key | |
|---|---|
| `:` | go to a kind (`:deploy`, `:svc shop`, `:pods /api`), or run a command such as `:ctx` or `:xray deploy` |
| `/` | filter: a pattern, `!pattern`, `-f fuzzy`, or labels as `-l app=web` |
| `Enter`, `Esc` | go into the thing under the cursor, and back out, all the way up to the contexts |
| `d` `y` `l` | describe, YAML, logs |
| `s` `e` `Ctrl-D` | shell (or scale), edit, delete |
| `Space` | mark a row, so that the next action applies to every marked one |
| `[` `]` `-` | the earlier, later and last command |

While you type a command, ekg lists what it may become, with short names and API groups. `↑` and `↓` choose; Enter and Tab do what they would without the list until you do.

The top line counts what is failing, not ready and well, and always ends with the cluster you are on, after `read-only` when nothing can be changed. The bottom line shows as many keys as fit.

JSON in logs is coloured, also behind a timestamp or a level, and `p` spreads it over several rows. The filter still goes by the line as the program wrote it. Lines without JSON stay as they are. A line that calls itself an error or a warning has that word coloured, and errors a mark in the margin. In the logs of several pods, what all their names begin with is left out on screen; the filter, `c` and `Ctrl-S` have the whole names.

Commands beyond the kinds the server has: `:ctx`, `:ns NAME`, `:pulse`, `:workloads`, `:all`, `:everything`, `:xray KIND`, `:helm`, `:can USER`, `:users`, `:groups`, `:pf`, `:dir PATH`, `:aliases`, `:help`.

`:all` shows what `kubectl get all` does: the kinds that the server counts as "all", custom resources among them if they ask to be. `:everything` shows every object of every kind, live like any other table, and in the whole cluster unless you name a namespace (`:everything shop`). It leaves out only readings from metrics-server, which are no objects, and the second copy of events in `events.k8s.io`.

## Settings

ekg reads K9s's files where K9s keeps them, and never writes to them: `config.yaml`, `aliases.yaml`, `hotkeys.yaml`, `plugins.yaml`, `views.yaml`, `jumps.yaml`, `skins/`, and the files per cluster and context. `K9S_CONFIG_DIR` and `K9S_SKIN` work as they do for K9s.

Without a skin, ekg keeps the terminal's own background and takes dark or light colours to fit it, if the terminal tells which it is. A skin colours every page, except that text too faint for its background is made darker or lighter until it can be read. `NO_COLOR` works too: nothing is told by colour alone.

It writes to `~/.local/state/ekg`, in files that nobody else can read: what you save with `Ctrl-S` (which goes to `screenDumpDir` if you set one), and the rows of the tables you last looked at. Those rows are what you see in the first moments of the next start, marked with their age, until the server answers. ConfigMaps, Secrets and custom resources are never kept that way, and nothing can be changed or deleted from such a row. Delete the folder whenever you like.

## Differences from K9s

- Left out: HTTP benchmarks, image vulnerability scans, charts, and the browser for saved screens.
- `:pulse` is a table instead of dials.
- `Esc` on the page a command opened goes up: to the namespaces if the page is about one of them, then to the contexts.
- Changing something that was deleted and made again since you opened the dialog is refused, not applied to the new one.
- A question that does not fit in the terminal is not asked.
- A drain checks for pods that cannot be evicted before it cordons the node.
- Nothing polls except CPU and memory, every 15 seconds, for the table on screen.

## Not to be confused with

[nobl9/ekg](https://github.com/nobl9/ekg), Essential Kubernetes Gauges, is a set of ready-made service level objectives for judging a cluster's health. It has nothing to do with this project.

## License

[MIT](LICENSE)

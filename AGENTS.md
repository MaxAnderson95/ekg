# ekg

A Kubernetes terminal UI in Blood. It covers what K9s users do every day (`PARITY.md` is the
checklist) and has to stay far faster than K9s. It is a reimagining, so K9s's keys and behaviour are
the guide and its internals are not.

## Map

- `net/`: `tls.blood` (OpenSSL), `client.blood` (one non-blocking HTTP/2 connection; every request is a stream on it). It holds requests back while the server takes no more streams and asks again for reads answered with 429 or 5xx, which their owners hear about as `.Held`. A change is never sent twice.
- `kube/link.blood`: `Link` signs in, dials, renews, reconnects, and moves to a new connection when the server sends GOAWAY. `Link.send` never blocks or fails; it answers a number for the request's events, or 0 when there is no connection. A server takes about 100 streams on a connection, so reads that stay open by the hundred go through `Link.send_aside`, over connections of their own. Those outlive the main connection (`Link.aside_generation`) and have room for about a thousand; `App.crowded` lets unused tables go before the one on screen has to wait.
- `kube/fetch.blood`: `Fetch`, one answer being put together. Use it for any one-off request.
- `kube/feed.blood`: `Feed`, a list kept live by a watch. Built-in kinds come as protobuf, each with its columns and row in one function pair picked by `decoder.blood`; everything else, config maps and secrets included, as the server's own table (`table.blood`). `Feed.fixed` shows rows from elsewhere.
- `kube/catalog.blood`: what the server offers, and which kind a word means.
- `view/table.blood`, `view/text.blood`: the two things a page can be. Pure state and painting. A line of `Text` may take several rows (wrapped, or spread JSON): `Text.strips` works them out for the lines on screen only, and everything else counts lines.
- `kube/follow.blood`: `Follow`, many containers' logs as one, a stream each, picked up again after restarts and lost connections. `containers.blood` reads a pod's containers.
- `view/look.blood`: how everything looks. The rules are at its head: what each tone and surface means. Pages name a tone and a surface, never a colour, and a new page follows the rules or changes them there.
- `view/frame.blood`: the bar above a page and the one below: title, tally, trouble, cluster, keys that fit, what is typed, news. `view/complete.blood`: the list over a command being typed. `view/level.blood`: which log lines call themselves errors.
- `view/reader.blood`: the page over the tables, either `doc.blood` (YAML, or laid out by `describe.blood`) or `logs.blood`. The status a description opens with comes from the same functions in `kube/` as the table's (`PodState`, `job_state`, `node_state`).
- `view/ahead.blood`: `Ahead`, the object under a resting cursor fetched before anyone asks, so `y`, `d` and `l` open at once on a slow link. Never a secret.
- `view/actions.blood`: which key changes what, what is asked first (`view/dialog.blood`) and what came of it. Changes are built in `kube/change.blood` and sent by `Batch`, which never sends one twice. Every patch and delete carries the uid of the object on screen.
- `view/transfer.blood`, `view/sweep.blood`: what `t` and `z` ask on pods.
- `kubectl/`: the only child processes on the cluster: shell, attach, edit (`Children.hand` lends the terminal), port-forwards, and copies and other commands out of sight (`Children.quietly`). `pbcopy` goes the same way, which is how text gets on a Mac's clipboard; elsewhere, and over SSH, `keep.blood` asks the terminal. None can wake the loop, which looks every 50 ms while `Children.is_busy`.
- `kube/blend.blood`: tables made of several live lists (`:workloads`, `:all`, `:everything`, `:pulse`, `:xray`). Where every object is a row of its own (`Blend.is_flat`), a watch event makes only its own row again, and the table is put in order again only when that shows. A list makes all rows again, and so do more changes out of sight than a part has rows. `kube/report.blood`: tables worked out once (`rbac`, `helm`, `uses`). A row's `what` names its own kind when a table mixes them.
- `view/own.blood`: our own pages, whose `Kind` has the group `ekg`. `view/guard.blood`: ends a port-forward when its pod is gone. `view/offers.blood`: local commands run on request: plugins, `helm`, `kubectl config`.
- `settings/`: K9s's own files, read and never written. `views.blood` has its custom views and jumps, `plugins.blood` its plugins, and `Settings.in_context` what one context adds.
- `doc/path.blood`: values out of JSON by JSONPath, and Go templates over them. A feed made `with_paths` ends its rows in such cells, at the price of whole objects.
- `doc/json_text.blood`: finds JSON in a line of text, to colour it and to spread it over rows. It works on the text, never on values, and its head says what counts as JSON.
- `kube/memory.blood`: rows kept on disk for the first moments of the next start. `Feed.borrow_from` does the same within a run.
- `kube/usage.blood`: CPU and memory, the one thing that is polled, and only for the feed on screen.
- `view/filter.blood`, `view/order.blood`, `view/drill.blood`: what the filter lets through, how cells compare, and where Enter, `o`, `z` and Shift-J go.
- `view/up.blood`: `page_above`, where Esc leads from the last page. Everything has a way up to the contexts.
- `view/jump.blood`: Enter where the user's jumps lead. `view/command.blood`: what a command line asks for.
- `view/app.blood`: pages, and who gets which key.
- `main.blood`: the event loop.
- `wait.blood`: waiting for the keyboard and the socket at once. `home.blood`: where the user's files are. These two, `kubectl/interrupts.blood`, and `Children` know that Windows differs; ask `home.on_windows()` rather than spreading `std.os.target()`.
- `net/roots.blood`: the authorities the system trusts, since our own OpenSSL knows no folder of the machine.

## Rules

- Nothing on the main thread waits: no blocking read, no DNS, no child process. Slow work goes to a helper thread the way `sign_in_desk` does it.
- `App.tend` runs before every sleep and is the only place that starts requests for pages. A request started anywhere else waits up to a second.
- After a reconnect (`Link.generation` changed) old streams are gone: ask again, keep what is on screen.
- Tables made of the server's kinds follow them when they are read again (`follow_catalog`).
- Whatever is asked for again after a failure waits longer each time (`ekg.net.pause`).
- A child process gets our context and our identity on its command line (`Config.kubectl_flags`, `Config.helm_flags`), because the kubeconfig can change under us.
- An empty context means that the user has not picked one yet. `Link` then stays idle, and whatever needs a
  cluster asks `App.lacks_context` first.
- Nothing is agreed to that the terminal is too small to show (`Dialog.fits`).
- Never poll the server for something a watch can tell us.
- Say what went wrong in the header, in words; never swallow a failure.
- Comments explain why. No em dashes.

## Checking a change

`dev/openssl.sh` once per worktree: it builds the static OpenSSL that every build links into
`vendor/openssl`. On a Mac, also `export MACOSX_DEPLOYMENT_TARGET=27.0`, the version ekg is for. Without it
Blood targets macOS 15, and `package.blood` cannot say otherwise.

`blood check`, `blood test`, then `blood build -o /tmp/opencode/ekg-NAME` and
`dev/drive.sh /tmp/opencode/ekg-NAME 120x20 '=:deploy' Enter ~0.2 @`. A feature counts once it has been
seen working against the live cluster and compared with `kubectl`. `dev/latency.py MARKER COMMAND...`
times launch and keypresses, `dev/first_paint.py` the first rows, `dev/switch.py` going to another kind, and `dev/proxy.py` puts a slow link or a CONNECT
proxy in between. `dev/fault/main.go` is an API server that misbehaves: refusals, GOAWAY, watches that end at once. `@FILE.png` as a key of `drive.sh` takes a picture; look at one after changing how something is painted, also with `LIGHT=1`, `MONO=1`, a skin, and at 40x10. Timings need `NO_COLOR` unset: without colours every paint goes over the screen once more.

Test on a throwaway [kind](https://kind.sigs.k8s.io) cluster, never on one somebody uses, and set
`K9S_CONFIG_DIR` to an empty folder so that your own K9s settings stay out of it. Speed only shows with
many objects: the timings in the README are from about 4,900 pods.

## Releases

An annotated `vX.Y.Z` tag runs `release.yaml`, which wants the same version in `package.blood` and in `VERSION`
in `main.blood`. `dev/release.sh` is what CI and releases both build with; `dev/standalone.sh` fails a build that
needs a library which does not come with the system. On Windows the static C runtime is named before the DLLs that
Blood links, so a new library there may bring `VCRUNTIME140.dll` back.

## Blood traps met here

- `if x is .Some(v)` binds a copy: to change it, `let y = v` and store it back. A list element changes in place, an option's payload does not.
- A `priv` method is private to its file, a `priv` function to its namespace.
- `str` has `push`, not `push_str`; bytes are `let raw: [u8] = s`.
- `Vec.pop` and `remove` fail on empty: write `try v.pop()`.
- Siblings need full paths: `ekg.kube.Row` inside `ekg.view`.
- A task can capture a bare `Channel`, not a struct holding one.
- `gzip.Decoder.push_bounded` may leave input unread; feed the rest back.
- Never write `x = y ?? x`, or reassign a `str` from a borrow of itself: the borrow checker can run for
  minutes. A check that takes over a minute has hit this; bisect by stubbing function bodies.
- `@target` on an `extern service` function does not excuse the caller: a call has to stand behind
  `if std.os.target() is .Windows` in the same function, or the other systems refuse to link it.
- The API server pretty-prints for curl; pass `-A ekg` to see what ekg gets.

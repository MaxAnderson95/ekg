# ekg

A Kubernetes terminal UI in Blood. It covers what K9s users do every day (`PARITY.md` is the
checklist) and has to stay far faster than K9s. It is a reimagining, so K9s's keys and behaviour are
the guide and its internals are not.

## Map

- `net/`: `tls.blood` (OpenSSL), `client.blood` (one non-blocking HTTP/2 connection; every request is a stream on it).
- `kube/link.blood`: `Link` signs in, dials, renews and reconnects. `Link.send` never blocks or fails; it answers 0 when there is no connection.
- `kube/fetch.blood`: `Fetch`, one answer being put together. Use it for any one-off request.
- `kube/feed.blood`: `Feed`, a list kept live by a watch. Built-in kinds come as protobuf, each with its columns and row in one function pair picked by `decoder.blood`; everything else, config maps and secrets included, as the server's own table (`table.blood`). `Feed.fixed` shows rows from elsewhere.
- `kube/catalog.blood`: what the server offers, and which kind a word means.
- `view/table.blood`, `view/text.blood`: the two things a page can be. Pure state and painting.
- `kube/follow.blood`: `Follow`, many containers' logs as one, a stream each, picked up again after restarts and lost connections. `containers.blood` reads a pod's containers.
- `view/reader.blood`: the page over the tables, either `doc.blood` (YAML, or laid out by `describe.blood`) or `logs.blood`.
- `view/ahead.blood`: `Ahead`, the object under a resting cursor fetched before anyone asks, so `y`, `d` and `l` open at once on a slow link. Never a secret.
- `view/actions.blood`: which key changes what, what is asked first (`view/dialog.blood`) and what came of it. Changes are built in `kube/change.blood` and sent by `Batch`, which never sends one twice.
- `view/transfer.blood`, `view/sweep.blood`: what `t` and `z` ask on pods.
- `kubectl/`: the only child processes on the cluster: shell, attach, edit (`Children.hand` lends the terminal), port-forwards, and copies and other commands out of sight (`Children.quietly`). None can wake the loop, which looks every 50 ms while `Children.is_busy`.
- `kube/blend.blood`: tables made of several live lists (`:workloads`, `:pulse`, `:xray`). `kube/report.blood`: tables worked out once (`rbac`, `helm`, `uses`). A row's `what` names its own kind when a table mixes them.
- `view/own.blood`: our own pages, whose `Kind` has the group `ekg`. `view/guard.blood`: ends a port-forward when its pod is gone. `view/offers.blood`: local commands run on request: plugins, `helm`, `kubectl config`.
- `settings/`: K9s's own files, read and never written. `views.blood` has its custom views and jumps, `plugins.blood` its plugins, and `Settings.in_context` what one context adds.
- `doc/path.blood`: values out of JSON by JSONPath, and Go templates over them. A feed made `with_paths` ends its rows in such cells, at the price of whole objects.
- `kube/memory.blood`: rows kept on disk for the first moments of the next start. `Feed.borrow_from` does the same within a run.
- `kube/usage.blood`: CPU and memory, the one thing that is polled, and only for the feed on screen.
- `view/filter.blood`, `view/order.blood`, `view/drill.blood`: what the filter lets through, how cells compare, and where Enter, `o`, `z` and Shift-J go.
- `view/jump.blood`: Enter where the user's jumps lead. `view/command.blood`: what a command line asks for.
- `view/app.blood`: pages, and who gets which key.
- `main.blood`: the event loop.

## Rules

- Nothing on the main thread waits: no blocking read, no DNS, no child process. Slow work goes to the helper thread the way `sign_in_desk` does it.
- `App.tend` runs before every sleep and is the only place that starts requests for pages. A request started anywhere else waits up to a second.
- After a reconnect (`Link.generation` changed) old streams are gone: ask again, keep what is on screen.
- Never poll the server for something a watch can tell us.
- Say what went wrong in the header, in words; never swallow a failure.
- Comments explain why. No em dashes.

## Checking a change

`blood check`, `blood test`, then `blood build -o /tmp/opencode/ekg-NAME` and
`dev/drive.sh /tmp/opencode/ekg-NAME 120x20 '=:deploy' Enter ~0.2 @`. A feature counts once it has been
seen working against the live cluster and compared with `kubectl`. `dev/latency.py MARKER COMMAND...`
times launch and keypresses, `dev/first_paint.py` the first rows, `dev/switch.py` going to another kind, and `dev/proxy.py` puts a slow link or a CONNECT
proxy in between. `@FILE.png` as a key of `drive.sh` takes a picture; look at one after changing how something is painted.

The test cluster is `KUBECONFIG=/tmp/opencode/kind/kubeconfig` (kind, two nodes, about 5,000 pods). It is
shared: make your own namespace for anything you change or delete.

## Blood traps met here

- `if x is .Some(v)` binds a copy: to change it, `let y = v` and store it back. A list element changes in place, an option's payload does not.
- `str` has `push`, not `push_str`; bytes are `let raw: [u8] = s`.
- `Vec.pop` and `remove` fail on empty: write `try v.pop()`.
- Siblings need full paths: `ekg.kube.Row` inside `ekg.view`.
- A task can capture a bare `Channel`, not a struct holding one.
- `gzip.Decoder.push_bounded` may leave input unread; feed the rest back.
- Never write `x = y ?? x`, or reassign a `str` from a borrow of itself: the borrow checker can run for
  minutes. A check that takes over a minute has hit this; bisect by stubbing function bodies.
- The API server pretty-prints for curl; pass `-A ekg` to see what ekg gets.

# Parity with K9s v0.60.0

What K9s does, taken from its key bindings, renderers and README. An item is checked once it has
been exercised against a live cluster, not when the code exists.

The bar is what someone administering a cluster would miss. Left out on purpose: HTTP benchmarks, image
vulnerability scans, the charts view, and the browser for saved screens.

## Foundation
- [x] Reconnect after a dropped connection, with backoff, keeping rows on screen
- [x] Renew plugin credentials before they expire, without freezing the screen
- [x] Sign-in: client certificate, token, token file, credential plugin
- [x] Every resource type the server offers, custom resources included
- [x] Contexts: list, switch, rename, delete, pick one at the start when none is set
- [x] Namespaces: list, use, all, 0-9 favourites, warp (`w`)
- [x] Flags: -A -n -c --context --cluster --user --kubeconfig --readonly --write --headless --crumbsless
      --as --as-group --token --insecure-skip-tls-verify --request-timeout; `info`, `version`, `completion`

## Command bar
- [x] `:resource [namespace] [/filter] [-f fuzzy] [label=value] [@context]`
- [x] Completion: kinds, our own words, namespaces and contexts
- [x] ctx, ns, alias, workload, can, dir, quit, help, portforward, xray, pulse
- [x] History: `-` last, `[` back, `]` forward

## Tables
- [x] Columns as K9s for pods, nodes, deployments, statefulsets, daemonsets, replicasets, jobs, cronjobs,
      services, endpoints, endpointslices, configmaps, secrets, namespaces, events, pv, pvc, storageclasses,
      serviceaccounts, roles, bindings, networkpolicies, pdb, crds, containers; server columns for the rest
- [x] CPU and memory from metrics-server, against requests, limits and capacity, with thresholds from config.yaml.
      Past the critical one, a share of a request stays yellow where K9s turns red: using more than was asked for is no failure
- [x] Sort: shift-n/a/p/s and per-kind keys, shift-left/right column select
- [x] Filter: regex, inverse `!`, labels `-l`, fuzzy `-f`
- [x] Marks: space, ctrl-space range, ctrl-\ clear; actions apply to every mark
- [x] Wide (ctrl-w), faults only (ctrl-z)
- [x] Header (ctrl-e), crumbs (ctrl-g), save (ctrl-s), refresh (ctrl-r)
- [x] Owner `shift-j`
- [x] Copy name `c`, copy namespace `n`, used by `u`

## Drill-down
- [x] Enter: workload to pods, service and network policy to pods, cronjob to jobs to pods, claim to the pods using it, node to
      pods, namespace to pods, crd to its objects; replicasets `z`, node `o`
- [x] Enter: pod to containers to logs, role to rules, context to where it was left

## Text views
- [x] YAML `y` with managed fields `m`, secret decode `x`, search n/N, copy, save, fullscreen, live refresh `r`
- [x] Describe `d`
- [x] Logs `l`, previous `p`, all containers `a`, since 0-6, autoscroll `s`, wrap `w`, timestamps `t`,
      mark `m`, clear, filter, copy, save, workload-wide logs

## Actions
- [x] Delete ctrl-d with propagation and force, kill ctrl-k
- [x] Edit `e`, scale `s`, restart `r`, set image `i`, rollback ctrl-l
- [x] Shell `s`, attach `a`, node shell
- [x] File transfer `t`, sanitize `z`
- [x] Port-forward shift-f with annotations, from a container too, list `f`, stop; ends with its pod, and a taken local port is refused
- [x] Cordon and uncordon, drain with options
- [x] CronJob trigger and suspend
- [x] Read-only mode disables every change

## Views
- [x] Workload, RBAC policy (`can u: g: s:`), users, groups, references
- [x] Helm releases, history, values, rollback, delete
- [x] Directory of manifests with apply, delete and edit
- [x] xray, pulse

## Configuration (reads K9s's own files)
- [x] Aliases, hotkeys and plugins with inputs, each also from the per-context files; plugin folders
- [x] Custom views (columns by JSONPath, not jq) and jumps
- [x] Skins
- [x] config.yaml: readOnly, noExitOnCtrlC, defaultView, screenDumpDir, portForwardAddress, thresholds, shellPod image and
      namespace, ui headless, crumbsless, skin and defaultsToFullScreen, logger settings except columnLock
- [ ] config.yaml: apiServerTimeout, enableMouse, useFullGVRTitle, logger columnLock, the rest of shellPod

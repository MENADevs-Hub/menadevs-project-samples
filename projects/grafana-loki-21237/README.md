<div align="center">

# Grafana Loki · PR #21237

### A real-world Go engineering task: the bloom gateway drops chunks that hold a single log line

**Production codebase. Pinned commit. Defect reproduced and fix verified.**

**MENADevs** · Engineering Tasks · December 2026

[Overview](#overview) · [The defect](#1-the-defect) · [The fix](#2-the-reference-fix) · [The task](#3-the-task) · [Verification](#4-verification) · [Working with the snapshot](#5-working-with-the-snapshot) · [Layout](#6-repository-layout)

</div>

---

<table align="center">
  <tr>
    <td align="center" width="220"><h1>23k</h1><b>files in the snapshot</b><br><sub>the full Loki source tree</sub></td>
    <td align="center" width="220"><h1>Go 1.25</h1><b>language</b><br><sub>module grafana/loki/v3</sub></td>
    <td align="center" width="220"><h1>1 file</h1><b>holds the defect</b><br><sub>pkg/bloomgateway</sub></td>
    <td align="center" width="220"><h1>Fail → Pass</h1><b>regression test</b><br><sub>before and after the fix</sub></td>
  </tr>
</table>

## Overview

[Grafana Loki](https://github.com/grafana/loki) is a widely used open-source log aggregation system. This task is built from a real production bug that the Loki team fixed in [pull request #21237](https://github.com/grafana/loki/pull/21237), merged on 24 March 2026 after a customer escalation.

The folder holds Loki's complete source tree at commit [`26c9810`](https://github.com/grafana/loki/commit/26c9810354b09c183c129fd89d6e0a5d87c84b93), the parent of that fix, so the defect is still present. The task metadata sits in [`.phoenix/metadata.json`](.phoenix/metadata.json). An engineer or an AI coding agent has to find the defect in a large, unfamiliar codebase and fix it without breaking existing behaviour.

The task tests the skills that real maintenance work needs: tracing a query across several services, reasoning about edge cases in time ranges, and making a minimal, correct change in production code.

<p align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/query-path-dark.svg">
  <img src="assets/query-path-light.svg" width="860" alt="Loki read path: a query goes to the index gateway, which finds the chunk refs, then to the bloom gateway's FilterChunkRefs, then to the querier. When only one chunk is in range and it holds one log line, the request has From equal to Through. Before the fix, a guard returned an empty response before blooms were checked, so the chunk was dropped. After the fix, the guard is removed, blooms are evaluated and the chunk is returned. The bug needs all three conditions: the range covers a single chunk, the chunk holds a single log line, and bloom filters are enabled for the tenant.">
</picture>
</p>

<p align="center"><b>Figure 1.</b> Where the defect sits in Loki's read path, and what the fix changes.</p>

---

## 1. The defect

Loki stores logs in compressed *chunks*. Each chunk reference records the timestamp of its first and last line, `From` and `Through`. When bloom filters are enabled, the index gateway asks the bloom gateway to remove chunks that cannot match the query before the querier reads them.

The bloom gateway's `FilterChunkRefs` began with a guard: if the request's start time equals its end time, return an empty response. That looks like a harmless shortcut, but a chunk that holds a **single log line** has `From == Through`. When a query's time range covers only that one chunk, the request the index gateway sends has the same start and end, and the guard silently drops the chunk.

The bug needs three conditions at once, which is why it surfaced only in a customer escalation:

1. The query's time range covers a single chunk. This happens with a narrow range on the frontend, or with a one-hour split on the querier.
2. That chunk holds exactly one log line.
3. Bloom filters are enabled for the tenant.

The result is a log line that exists in storage but never appears in query results, with no error to explain why.

## 2. The reference fix

The upstream fix removes the guard and keeps the check that rejects a range whose end comes before its start ([`pkg/bloomgateway/bloomgateway.go`](pkg/bloomgateway/bloomgateway.go)):

```diff
@@ -220,13 +220,8 @@ func (g *Gateway) FilterChunkRefs(ctx context.Context, req *logproto.FilterChunk
 		sp.End()
 	}()
 
-	// start time == end time --> empty response
-	if req.From.Equal(req.Through) {
-		stats.Status = labelSuccess
-		return &logproto.FilterChunkRefResponse{
-			ChunkRefs: []*logproto.GroupedChunkRefs{},
-		}, nil
-	}
+	// We must not shortcut requests with start time == end time, because there is a valid case when
+	// a chunk can contain a single log line which results in ref.From being equal to ref.Through.
 
 	// start time > end time --> error response
 	if req.Through.Before(req.From) {
```

The upstream pull request also added local debugging configurations and a bloom inspection tool under `tools/bloom/filter-test/`. Neither is needed for the fix.

## 3. The task

| Field | Value |
| --- | --- |
| Instance | `mena-helix/grafana__loki__21237` |
| Upstream | [grafana/loki#21237](https://github.com/grafana/loki/pull/21237) · *fix: Bloom index gateway skipping chunks with 1 log line* |
| Base commit | [`26c9810354b09c183c129fd89d6e0a5d87c84b93`](https://github.com/grafana/loki/commit/26c9810354b09c183c129fd89d6e0a5d87c84b93) (24 March 2026) |
| Language | Go 1.25 (module `github.com/grafana/loki/v3`) |
| Where the defect lives | `pkg/bloomgateway/bloomgateway.go`, in `Gateway.FilterChunkRefs` |
| Expected outcome | A request covering a single-line chunk returns that chunk, and every existing test in the package still passes |

The defect sits in one file, but finding it is the hard part. It means following a query from the frontend through the index gateway to the bloom gateway, in a repository of more than 23,000 files, and recognising that a single-line chunk makes the time range zero-length.

## 4. Verification

We checked the snapshot and the fix on 1 December 2026.

| Check | Result |
| --- | :-: |
| The snapshot matches `grafana/loki` at `26c9810` | ✅ |
| The defect is present: `bloomgateway.go` is identical to the base commit | ✅ |
| The package's existing tests pass on the snapshot | ✅ |
| A regression test for a single-line chunk **fails** on the snapshot | ✅ |
| The same test **passes** once the upstream fix is applied | ✅ |
| The package's existing tests still pass with the fix | ✅ |

**Snapshot integrity:** all 43 top-level entries were compared against the upstream tree at the base commit. Every file is byte-identical, with three expected differences: the task metadata in `.phoenix/`, this page (Loki's own README is kept as [`README.upstream.md`](README.upstream.md)), and two symbolic links that a plain file copy does not preserve (`.claude/skills` and `operator/website/node_modules`).

**Reproducing the defect:** to confirm the defect independently, we wrote a regression test that sends the bloom gateway a request for one chunk whose `From` equals its `Through`. The tests ran with Go 1.25.14 (the `golang:1.25` image) and the vendored dependencies.

<details>
<summary><b>Regression test</b></summary>

```go
// A chunk that holds a single log line has From == Through. When a query covers
// only that chunk, the index gateway sends the bloom gateway a request with
// From == Through, and the chunk must still be returned (grafana/loki#21237).
func TestBloomGateway_SingleLineChunkIsNotSkipped(t *testing.T) {
	tenantID := "test"
	cfg := Config{Enabled: true, WorkerConcurrency: 2, BlockQueryConcurrency: 2, MaxOutstandingPerTenant: 1024}

	gw, err := New(cfg, newMockBloomStore(nil, nil, nil), log.NewNopLogger(), prometheus.NewRegistry())
	require.NoError(t, err)
	require.NoError(t, services.StartAndAwaitRunning(context.Background(), gw))
	t.Cleanup(func() {
		require.NoError(t, services.StopAndAwaitTerminated(context.Background(), gw))
	})

	ts := mktime("2023-10-03 10:00")
	chunkRefs := []*logproto.ChunkRef{
		{Fingerprint: 1000, UserID: tenantID, From: ts, Through: ts, Checksum: 1},
	}
	req := &logproto.FilterChunkRefRequest{From: ts, Through: ts, Refs: groupRefs(t, chunkRefs)}

	res, err := gw.FilterChunkRefs(user.InjectOrgID(context.Background(), tenantID), req)
	require.NoError(t, err)
	require.Len(t, res.ChunkRefs, 1, "the single-line chunk was dropped")
	require.Len(t, res.ChunkRefs[0].Refs, 1)
}
```

| Run | Result |
| --- | --- |
| Snapshot (before the fix) | `FAIL`: the response is empty, so the single-line chunk was dropped |
| With the upstream fix | `PASS` |

</details>

## 5. Working with the snapshot

The snapshot vendors its dependencies, so it builds and tests offline:

```bash
go test -mod=vendor ./pkg/bloomgateway/    # the package that holds the defect
make test                                  # the full unit-test suite
```

Loki's own contributor guide for agents, [`AGENTS.md`](AGENTS.md), and its Go skill for coding assistants, [`.cursor/skills/go/SKILL.md`](.cursor/skills/go/SKILL.md), are part of the upstream tree and apply unchanged.

## 6. Repository layout

```
grafana-loki-21237/
├── .phoenix/metadata.json     Task metadata: instance, base commit, title
├── README.md                  This page
├── README.upstream.md         Loki's own README, unchanged
├── assets/                    Figure for this page (light and dark)
├── pkg/                       Loki's packages
│   └── bloomgateway/          Bloom gateway: where the defect lives
├── cmd/                       Binaries: loki, logcli, and others
├── clients/                   Log shipping clients
├── operator/                  Kubernetes operator
├── production/                Deployment configurations (Helm, Docker, and others)
├── integration/               Integration tests
├── docs/                      Loki documentation sources
├── tools/                     Developer tools
├── vendor/                    Vendored Go dependencies
├── AGENTS.md                  Upstream development guide for agents
└── LICENSE · LICENSING.md     AGPL-3.0, with Apache-2.0 folders listed in LICENSING.md
```

Grafana Loki is developed by Grafana Labs and licensed under AGPL-3.0, with some folders under Apache-2.0 (see [`LICENSING.md`](LICENSING.md)). The source is included unchanged for evaluation purposes.

---

<div align="center">

**MENADevs** · [hello@menadevs.io](mailto:hello@menadevs.io) · [www.menadevs.io](https://www.menadevs.io/)

</div>

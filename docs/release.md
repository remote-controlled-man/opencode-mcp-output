# Replyfold release scope

[简体中文](release.zh-CN.md) · [Quick start](../README.md) · [Configuration](guide.md) · [Evidence](research.md)

**Make one promise in a stable release.** For a selected, successful MCP call, carry the supplied text, native files and structured JSON together into OpenCode’s next request when the result can be matched unambiguously. Preserve the program’s return value. When matching fails, leave the output alone.

[1.0 RC1](releases/v1.0.0-rc.1.md) proposes this scope for the first stable release. It uses the same six runtime files as v0.15.0. [Trial instructions](try-rc.md) cover installation, feedback and rollback. Installing the plugin alone selects no tools. For a conservative deployment start with just `tools` and a server that declares `outputSchema`.

## What to support

| Status | Surface | Release decision |
| --- | --- | --- |
| Core | `tools`, Direct, whole-result Code Mode, unique array and flat-object batches | Keep the default behavior for selected tools. Protect file bytes, JSON and caption association in every release. |
| Optional | `deduplicate` | Keep as a per-tool setting. It can remove a long standalone copy while preserving the JSON value. Consumers may need the separate block. |
| Explicit exception | `allowMissingSchema` | Retain for known servers only. OpenCode can infer JSON from text. Inference does not establish that the server supplied structured data. |
| Advanced | `compactFullText` and `opencode-mcp-output/restore` | Maintain the `full_text/v1` decoder and round-trip tests. Enable encoding only for consumers that accept a different JSON view of one result. |

The [real-server captures](real-tools.md) show why the default matters. A chart needed JSON in Direct and a separate SVG in Code Mode. A screenshot with only text and a PNG had no third block to restore. [Non-chart measurements](nonchart.md) found exact duplicates in 18 of 28 cases. The other ten saved nothing. A smaller output is a useful option, never a release guarantee.

## What to keep experimental

These settings **already ship**. Keep existing configurations working and leave them out of the starter configuration. All require a tool in both `tools` and `onDemand`. See the [configuration guide](guide.md#read-fields-or-pages-on-demand) before combining them.

| Workflow | Options | Evidence needed for broader use |
| --- | --- | --- |
| Read a field or page | `onDemand`, `readLimitBytes`, `batchRead`, `previewReads`, `stableReader` | Demonstrate recovery after real host lifecycle changes or decline the reference safely. Count [extra turns](on-demand.md) and definitions. |
| Select the first view | `firstRead`, `guardedFirstRead`, `autoPreview`, `autoRead`, `cacheAwarePreview` | Match full-result accuracy on independent tasks including wrong selections. Measure [cost and latency](feedback.md) together. |
| Reuse visible results | `reuseDocuments` | Check [document changes](history.md), missing context and scope boundaries. An identical result in view can cover a repeat. A path alone cannot. |
| Check or refresh a file | `currentFile` with optional `fill`, `refresh` and `cacheScope` | Require a verified source read after edits and respect permission changes. Test [transport limits](native.md) and [cache variability](prefix.md) before extending support. |

**No automatic migration.** To return to the core, replace the plugin options with the original `tools` list for schema-declaring servers, restart and begin a fresh session. Review any schema exceptions separately. Removing the configuration does not erase retained messages.

## What stays in research

- **Close general history compression.** Keep the original history. The [paired model check](live-prefill.md) found a silent error. [Calibrated replay](calibrated-prefill.md) found too little savings to justify another paid pilot. There is no history-compression setting to toggle.
- **Retain the local preparation optimization** in [the benchmark planner](../tests/longtext/prefill_fast.py). It reuses work for one fixed archive and owner, and rechecks authority on dispatch. It does not accelerate installed plugin calls or create a shared document store.
- **Keep the ordinary catalog intact.** [Restricted catalogs](catalog.md) need a host constraint. [Deferred schemas](discovery.md) add lookups and lack evidence of reliable autonomous tool selection.

## Release checks

1. Run `npm test` on Node 24. Check the [package contents](../tests/package.test.mjs) and both [decoder paths](../restore.mjs). No research runner, snapshot or captured request belongs in the package.
2. Exercise the [CLI matrix](compatibility.md) against the unpacked package. Include unselected tools, projections, ambiguous batches and exact PNG bytes. The scripted endpoint verifies request contents. It cannot establish model accuracy.
3. Before widening any default, compare it with the core on matched inputs. Require correct, current answers with permission checks, account for reads, retries and lost cache credit, and report regressions by workload. For the closed history study, revisit only with new evidence for a repeatable net cost saving above 10% and a trusted authorization check at send time.

### Installation and rollback

- **Separate pins** · Regular installs stay on `v0.15.0`. The [trial example](../examples/opencode-rc.json) selects `v1.0.0-rc.1`. The [package check](../tests/package.test.mjs) compares both pairs of snippets and requires identical settings apart from the package reference.
- **Candidate** · Inspect `npm pack --dry-run --ignore-scripts`. Run the [demo and compatibility suite](compatibility.md#run-one-version) with `PLUGIN_DIR` set to the unpacked candidate. A passing local package test does not verify a GitHub download.
- **Distribution** · Test the [pinned chart example](guide.md#try-it-with-an-actual-chart) from a fresh project, without a shadowing local plugin. Check both modes, then enable exact deduplication. Only the separate SVG should disappear. Check that removing the entry and restarting restores the host behavior.
- **Upgrade** · Keep one entry. Save the working package reference and options before changing the pin. To roll back, restore that reference and those options and restart. No automatic version change is needed for existing users.

### Deciding on 1.0

Count independent trial reports by CLI version, platform, tool family and mode. Separate scripted demos from real tool use, and UI observations from inspected requests. Follow up on setup failures as well as missing blocks. Public reports are self-selected and cannot supply an adoption or success rate.

Before promoting RC1, seek independent reports on both routes and at least one non-chart tool. Reproduce failures with synthetic data. Hold promotion for unexplained data loss, incorrect associations, permission regressions or failed rollback. Keep experimental features off by default.

[Runtime modules](design.md#runtime-map) · [Package manifest](../package.json) · [Study archive](research.md#release-notes-and-study-summaries)

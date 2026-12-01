# Scripts

Four files, copied unchanged from the older skills. This page describes them from those skills' own documentation; its writer did not read the files. Where a file and this page differ, the file's header is the record, the stricter rule wins and the difference is reported.

## 1. Files

| File | What it is | Origin | Status | Who may run it |
|---|---|---|---|---|
| `plan.schema.json` | The plan contract of record. | Reply autopilot | Version 1 [PROVEN on chat]. Version 2 fields [PROPOSED]. | Nobody. The checker reads it. |
| `lint-reply.mjs` | The deterministic checker. Rule ids V1 to V6, P1 to P19, B1 to B13, C1, C2, W1 to W5. | Reply autopilot | In a binding's own checker: V1 to V6 and P1 to P17 [PROVEN on chat], the mail body screen [PROVEN on mail], the rest [PROPOSED]. The shipped copy is [PROPOSED] as the authoritative checker until cutover 1b. | Only the binding's `lint` or `store-draft` operation, with the profile pinned. Never a model directly. Never by hand in an unattended run. |
| `tick-prompt.md` | The prompt for one unattended tick, with the five modes. | Reply autopilot | [PROPOSED] until cutover 1c: one attended clean run per mode. | The launcher. The prompt prefix stays byte-identical; run parameters come last. |
| `export-board.mjs` | The board helper: `export`, `health`, `post`. | Operations board | `export` and `health` never write [DOCUMENTED]. `post` writes one message under a persisted client message id and reads it back [PROVEN]. | See section 2. |

## 2. When each may run

1. `export` and `health`: any attended session, freely.
2. `post`: only with a persisted client message id. An unattended run posts only through the binding's `board-post` operation.
3. The lint and the tick prompt: only through the binding's operations.

Verify: the binding's verb map names the operation that wraps each script.
Hold if missing: while cutovers 1b and 1c are undated, the binding's own checker and prompts stay authoritative.

## 3. Helper exit codes

| Command | Codes |
|---|---|
| `export` | 0 complete. 1 error or incomplete. |
| `health` | 0 clean. 4 findings. 1 read error, which takes precedence. |
| `post` | 0 verified. 2 rejected. 3 UNCERTAIN. |

These are never read as verb codes. Helper 3 is not "cap". Helper 4 is not "paused". UNCERTAIN is this skill's UNVERIFIED. On helper 3, re-run the same command: it reconciles first and posts at most once. Never use a fresh id.

## 4. Old reference names

The tick prompt and the lint header may name files of the older skill.

| Old name | Read as |
|---|---|
| architecture | architecture-and-binding |
| guards-and-plan | guarded-send |
| control-plane | control-plane-and-authority |
| context-pack, crm-and-identity | context-crm-identity |
| telegram | channel-telegram |
| email | channel-email-tickets |
| outcomes-and-growth | outcomes-and-metrics |
| evals-and-graduation | evals-graduation-failures |
| security-and-injection | unchanged |
| infra-ops-loops | ops-loops-and-cadence |
| system-one-judgments | architecture-and-binding, section "Tiers" |

Where a copied file and this skill differ, the stricter rule wins and the difference is reported.

## 5. Known limits

- Helper masking covers secret-shaped strings and IPv4 addresses only. Check everything else by hand before `post`.
- `health` checks that the line prefixes exist, not what they say.
- An identical second update is treated as a replay and is not posted.

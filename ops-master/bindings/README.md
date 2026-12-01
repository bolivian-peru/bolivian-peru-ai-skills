# Writing a binding

## 1. What a binding is

A binding is the one file that holds every brand value this skill needs: tenant, channels, verbs, stores, authority matrix, lint profile, offers, thresholds, schedule, known gaps, owner decisions, facts whitelist, sales loops, partner program, campaigns, public platforms and boards. One worker loads exactly one binding. The core names the keys and fixes what a missing key does. The binding gives the values. Brand facts live nowhere else.

The contract is [bindings/TEMPLATE.md](TEMPLATE.md): twenty headings in fixed order. Headings 1 to 14 are [PROVEN in two filled bindings]. Headings 15 to 20 are [PROPOSED].

## 2. Rules

The rules are owned by [references/architecture-and-binding.md](../references/architecture-and-binding.md), section "Binding rules". In short:

1. As built and dated. Describe what is deployed, not the repository and not a plan.
2. `unknown` means not read. `unset` means nobody set it, with a reason. A blank is a missing key.
3. Names, never values: verb names, store names, register ids. No secret, token, phone number, chat id, address or customer datum.
4. Code wins over the verb table. When they differ, correct the table and record a gap.
5. Point at live sources for prices, stock and caps. Never copy them.
6. A binding may lower a ceiling or tighten a lint value. It never raises a core ceiling or drops a required rule group.
7. A gap names what it blocks and its closing condition, and blocks graduation of the classes it touches.
8. Nothing comes from another binding.

## 3. Writing one from what already runs

1. Inventory workers, dispatchers, stores and schedules: every scheduled job, the one sender per channel, every store of heading 5, and which host runs each.
   Verify: each job's last result, read at its source. "Enabled" proves nothing.
2. Read the controls and write the status snapshot with proof grades: kill switch, pauses, halts, send pause, approval window, autosend list, audit log, selftest.
   Verify: every row has a grade, a source and a time from this cycle.
3. Fill headings 1 to 14 from what the code does, not from what a document says. A threshold the code does not hold is `unset`.
   Verify: each verb row checked against the dispatcher's own list.
4. List every prompt-only rule as a gap.
   Verify: every "Enforced where" cell that names a prompt has a GAP-n row.
5. List every row above a core ceiling as a deviation row, with its owner order.
   Verify: register id, date and scope on each row.
6. Fill headings 15 to 20, or leave keys `unset`, knowing which lanes stay on hold: outreach and partner first contact (15), the proactive lane (16), listing changes (17), each campaign (18), each public platform (19), board posts (20).
   Verify: each held lane appears in the preflight table with its reason.
7. Run the conformance checklist of the template.
   Verify: fourteen points pass, or the failing point is reported.
8. The owner reviews headings 6, 12 and 14.
   Verify: a dated owner yes, recorded on the board.
9. Commit the binding the day policy changes, and name the authoritative copy.
   Verify: heading 1 names it, and it matches what is deployed.

A run under this skill starts no worker and changes no control while doing this.

## 4. Mapping an older reply-autopilot binding

| Older binding | This skill |
|---|---|
| Headings 1 to 14 | Map in place, same names and order. |
| Gap ids G-n | GAP-n. |
| Class names | Unchanged. |
| Lint profile | Unchanged. |
| Contract operations | Unchanged. Sixteen new ones are added, each `none (packet)` until built. |
| Exit codes | Unchanged. |

What changes meaning:

1. The promotion floor is higher: at least 50 drafts over at least 5 days with at least 90 percent sent unedited. Earlier graduation evidence is re-checked and no class is carried to L3.
2. Owner-only action rows cap at L1.
3. Outreach and public posts get their own rows in the authority matrix.
4. A class that sends above its ceiling becomes a deviation row. The ceiling does not move.
5. Tickets stay `draft-only` until the ticket body screen and whole-body read-back exist.

What to add:

1. Heading 3: rows for public posts and the two public platforms, and the consent column.
2. Heading 4: the sixteen new operations.
3. Heading 5: policy register, opt-out stems, skip list, send ledger, outreach register, journal, dossiers.
4. Heading 6: the ten rows the older matrix lacks, from Proactive to Lift a named pause.
5. Heading 9: every key the older binding lacks, as `unset`.
6. Headings 15 to 20. Until they are filled, the proactive lane, outreach, listing changes and the public platforms stay on hold.

Verify: the conformance checklist passes on the mapped file.

## 5. Mapping other older inputs

| Older input | Its part | Goes to heading |
|---|---|---|
| Chat CRM skill binding | Identity and consent | 1 and 3 |
| | Where things live | 5 |
| | Verb map | 4 |
| | Control plane and limits | 2, 9 and 10 |
| | Authority | 6 |
| | CRM and board mapping | 20 and 5 |
| | Known gaps | 12 |
| Operations board inputs block | Objectives and priority order | 20, and the work order inside rank 3 |
| | Matrix and owner-only set | 6 |
| | Caps | 9 |
| | Systems of record | 1 |
| | Channels | 3 |
| | Control plane | 2 and 5 |
| | Never-touch list | 12 and 6 |
| | Fact source | 5 |
| | Stream index | 20 |
| Outreach engine input block | Offer, niche, market, campaign, data sources, sending identity, caps, escalation contact, legal bases | 18 |
| | Permitted self-claims | 15 |

What does not map:

- The board skill's two upper levels, acting within caps and acting with a notice, both become L3 here. Neither raises a ceiling.
- The outreach engine's grant of automatic sending after a count of approvals is dropped. Cold sends never graduate.
- The chat skill's autosend classes enter the autosend list only with a graduation record. Without one they are deviation rows.

An older input may be looser than this skill. Where it is, the core rule stands and the difference becomes a gap or a deviation row.

## 6. Common mistakes

- Copying a value from a sister project.
- Writing a cap as prose instead of a counted value with its source.
- Leaving a threshold blank instead of `unset`.
- Describing the repository instead of what is deployed.
- Recording an owner order without date and scope.
- Treating a filled row as a grant. A binding records authority; it does not create it.

# How to read a runbook

OzarLand pages all follow the same structure, so that you can find what you need quickly, even under pressure.
Five minutes here will save you time on every page you read afterwards.

## The block at the top

Every page starts with a block of metadata. Read it first: it tells you whether the page applies to your platform.

```yaml
status: lab-verified                  # how much it has been checked (below)
openstack_releases: ["2026.1"]        # releases on which it was observed
deployment_methods: [kolla-ansible]   # how the platform was deployed
environment:                          # the conditions that matter
  network: ml2/ovs (VXLAN)
risk: state-changing                  # the most dangerous step in the page
```

If your release, deployment method or network backend differs, the page may still help, but read it as a lead,
not as a recipe.

## What the status means

| Status | What it means |
|---|---|
| `draft` | Written; its commands have not been run by anyone other than the author. |
| `lab-verified` | Its commands were run on a lab by someone other than the author, on the release stated in the page, and behaved as the page says. |
| `validated` | Confirmed by a human operator, other than the author, on a real platform. |
| `experimental` | Possibly outdated, or confirmed only under narrow conditions. |

How many pages carry each status today: [page statuses](../docs/knowledge-lifecycle.md#page-statuses).

How much to trust each one: a `draft` is a good lead, so check each step; a `lab-verified` page's commands work, but
production may differ; a `validated` page is the strongest level, but still check the release; an `experimental`
page needs its warnings read carefully.

Many pages are written and lab-tested by AI agents, then reviewed independently; `validated` always means a human
operator confirmed it. [How OzarLand is built](../docs/how-ozarland-is-built.md) explains who does what.

The **Validity and limits** section near the end of every page says exactly what was and was not tested. A
solution that worked somewhere is documented as exactly that, never as universal.

## The sections, in order

1. **Symptom**: what you see. Compare it carefully with what you see.
2. **Impact**: who and what is affected.
3. **Quick checks**: three to five **read-only** commands that confirm you are on the right page.
4. **Diagnosis**: how to find the cause, still read-only.
5. **Possible causes**: the known causes and how to tell them apart.
6. **Resolution**: the fix for each cause. This is where commands change things.
7. **Verification**: how to prove it is fixed and nothing else broke.
8. **Validity and limits**: where the page was observed, and what was not tested.

Read sections 1 to 5 before running anything in section 6.

## The warnings

| Marker | Meaning | What to do |
|---|---|---|
| no marker | Read-only: observes, changes nothing | Safe on any platform you can access |
| ⚠️ **State-changing** | Changes the platform in a bounded, reversible way (restart a service, disable a host) | Understand the warning; do it on a platform you are responsible for |
| 🛑 **Destructive** | Can lose data, interrupt workloads, or cannot be undone | Check the precondition, take the backup, and get a second pair of eyes if you are new |

As a newcomer: run the read-only steps freely on a lab or a test project, and leave the ⚠️ and 🛑 steps to
platforms you own and understand.

## Placeholders

Commands use placeholders in angle brackets: `openstack server show <server-id>`. Replace them with your own
values. Lines marked `**Kolla-Ansible:**` or `**Any:**` give variants for a deployment method; `Any` works with
the OpenStack CLI whatever deployed the platform.

## Go further

- Next on the path of OzarLand: [what a VM creation goes through](https://academy.ozarland.com/runbooks/diagnostics/what-a-vm-creation-traverses-and-tracing-by-request-id/), in [stage 5, Repair](https://ozarland.com/repair/).
- Next on the newcomer path: the [reading path through the runbooks](reading-path.md).
- [VM runbooks](https://academy.ozarland.com/runbooks/): every runbook follows this structure.
- [Deployment patterns](https://academy.ozarland.com/deploy/): deployment patterns follow a similar structure, with context and choices
  instead of symptoms.
- The [content conventions](../docs/conventions/README.md) behind this page, for contributors.

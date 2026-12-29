---
name: instabox-efficiency
description: Use before creating, forking or resizing an instabox box, when running builds, tests or agents on instabox, when writing a script that calls `instabox create`, or when asked why instabox costs so much, where the credits went, or how to spend less.
---

# instabox efficiency

Get the most useful work out of each credit. Use as many boxes as the work keeps busy, and never skip a check the change needs. Cut the waste: idle cores, idle boxes, repeated setup, repeated builds, forgotten disks.

Nothing here is a cap. If the work needs a bigger box, more boxes or a longer run, use them. The user's own instructions come first.

The official `instabox` skill covers the commands. This one covers the choices that decide the bill.

## What costs money

List prices on 2026-12-29. Check https://instabox.sh/docs/account/pricing.md before you quote them.

| Resource | Price | Billed when |
|---|---|---|
| 2 cores / 4 GB | $0.017 an hour | Running |
| 4 cores / 8 GB (default) | $0.034 an hour | Running |
| 8 cores / 16 GB | $0.068 an hour | Running |
| 16 cores / 32 GB | $0.136 an hour | Running |
| `/data` disk past the plan's included amount | $0.08 per GiB a month | Until the box is deleted, also while paused or stopped. The allocated size counts, not the used size |
| `/insta_volume` | $0.08 per GiB a month | While the files exist |
| Snapshots, the system disk, a paused box's cores and memory | Free | |

Included disk across all boxes: 200 GiB on Pro, 1 TiB on Builder, 5 TiB on Team. Monthly credits that come with a plan do not roll over.

## Before you create a box

1. Run the narrowest useful check first: the changed package, file or test. If a machine you already have can run it, use that.
2. Work out what the job needs: how many cores it keeps busy at once, its peak memory, how long it runs, what it waits on. "Heavy" and "to be safe" are not needs.

   These are examples, not limits. Go straight to the size the job needs:

   | Work | Usual fit |
   |---|---|
   | A script, one agent, a job that waits on a network or a model | 2 cores |
   | One package's build or tests, an ordinary test suite | 4 cores |
   | A large parallel compile, or one compiler process that needs over 6 GB | 8 cores |
   | Work that keeps 16 cores busy or needs over 14 GB | 16 cores |

3. State the size and the reason in one line, then create it:

   ```sh
   instabox create --name NAME --vcpus 4 --mem-mib 8192 \
     --auto-suspend 5m --delete-after 12h --meta session=ID
   ```

   `--delete-after` is for temporary boxes. Leave it off a box that someone keeps, such as a development box, or whose work can outlast the deadline.

   The free plan has one size and a fixed idle pause: leave out `--vcpus`, `--mem-mib` and `--auto-suspend` there.

Do not copy a size from an old script, snapshot or box. A script that hardcodes 16 cores spends eight times the price of 2 cores on every run. In a script you write, make the size a required argument.

Reuse your own box for the next step. A new box pays for its setup again. For a single command, `instabox run --push . -- 'CMD'` deletes its own box.

## Pay for setup once

- **Snapshots are the cache.** Install the toolchain, fetch dependencies, finish one build, save a snapshot, start later boxes from it. Refresh it when the lockfile or toolchain changes. A snapshot holds the credentials in HOME, so sign out first if others will use it.
- **Build once.** Compile on one box, then `instabox fork NAME --count N` or copy the binaries. Do not compile one commit on several boxes.
- **Snapshots with `sizeLocked` start at the size of the box they came from.** Shrink that box before you save, or keep one snapshot per size. To shrink a box that has started, run `instabox resize NAME --vcpus N --mem-mib M`. If it refuses, add `--restart`: files stay, running programs end, and the reboot can take minutes.
- **Forks copy the source's disk size.** Five forks of a 120 GB box allocate 600 GB. Leave `/data` at 20 GB and grow it when it fills.
- **The system disk is free.** It has about 8 GB spare on the default template. Put toolchains there before you grow `/data`.
- **Park large files in a snapshot**, and keep `/insta_volume` for files that running boxes share.

## While it runs

- **Pause for every gap over about 30 seconds.** In one test, a pause took 4 to 8 seconds and a resume about 2, and programs stay in memory. A box you suspended does not wake by itself:

  ```sh
  instabox exec NAME -- 'CMD'; instabox suspend NAME
  instabox resume NAME && instabox exec NAME -- 'NEXT'
  ```

- **Do not pay for thinking on a large box.** If the agent runs outside the box, send only commands to it. If the agent lives in a box, keep that box small and send heavy work to a second one that you pause.
- **Split when each share runs much longer than its setup.** Ten busy boxes for one hour cost the same as one for ten hours. If every box first builds for 5 minutes to run 1 minute of tests, use one box.
- **Check the size on a long job.** A few minutes in, read `instabox metrics NAME`. If most cores are idle, resize at the next step.
- **Cover short memory peaks with swap.** Memory is over half the price. If a job has few busy cores and brief peaks, enlarge `/data/swapfile` instead of doubling the box. Move up a size if it swaps all the time.
- **Cap runaways:** `--max-run-minutes N` on the box, `--timeout` on `exec`, fail-fast on tests.
- **Keep quiet jobs awake.** Idle pause ignores network use. Keep `instabox jobs wait NAME JOB` running for a background job that uses little CPU.

## Clean up

This applies to the temporary boxes you made. Keep a box that the user wants to keep, and pause it. The task is not done until the rest are gone.

1. Copy the results out. `--delete-after` erases the box even in the middle of work, and a fork inherits the source's deadline unless you pass a new one.
2. Delete the box: `instabox rm --yes NAME`. A paused box still holds its disk. To keep a setup, save a snapshot first, then delete.
3. A paused box cannot be saved: resume it first. If saving a running box fails on a filesystem freeze, run `instabox stop NAME` and save it while it is stopped.
4. Delete snapshots you made that a newer one replaces.
5. Check that `instabox ls --meta session=ID` shows only boxes you kept on purpose. In scripts, delete in an `EXIT` trap.
6. Report the cost in one line: boxes, size, hours, dollars, and any waste to avoid next time.

Leave boxes you did not make alone. Report their name, size and last use. Before you delete one with permission, compare its commits and uncommitted files with the main branch, and save a snapshot when anything is unmerged.

## Find the waste

Run the audit when someone asks where the credits went. It only reads:

```sh
python3 scripts/audit.py              # this month's cost, and each box that wastes money
python3 scripts/audit.py --by-box     # also the month's spend by size and by name
```

`--by-box` needs an API key in `INSTABOX_API_KEY`. The scope `machines:read` is enough. Ask before you create one, set `--expires-in-days 1`, and revoke it after.

Fix the findings in this order: sizes hardcoded in scripts, boxes nobody deleted, idle time, repeated builds. `instabox metrics` covers only the last 24 hours, so an old box's real CPU use is unknown. Say so when you estimate savings.

## Limits

Stay inside the plan. Do not open extra free accounts or move work between accounts to get past a limit. GPU boxes cost far more per hour, and a macOS box bills at least 24 hours. If the user has not asked for one, check with them first.

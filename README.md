<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/banner-dark.svg">
    <img alt="instabox efficiency: more work from each credit" src=".github/assets/banner-light.svg" width="100%">
  </picture>
</p>

<p align="center">An agent skill that stops coding agents from wasting instabox credits.</p>

<p align="center">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-0B7A4B?style=flat-square"></a>
</p>

[instabox](https://instabox.sh) bills a box for each second that it runs, and a box with 16 cores costs eight times as much as a box with 2. Agents often pick the largest size, leave the box on while they think, and forget to delete it. This skill makes the agent size each box for the job, pause it in every gap, and delete temporary boxes at the end. It does not limit how many boxes an agent uses or which checks it runs.

## Install

```sh
npx skills add hridaya423/instabox-efficiency
```

The skill uses the [instabox CLI](https://instabox.sh/docs). Install the official instabox skills too, because they teach the commands:

```sh
npx instabox@latest skills install -y
```

## Usage

The agent loads the skill when it is about to create a box or write a script that creates one. You can also ask for it:

```text
Use instabox-efficiency to find out where my instabox credits went.
```

| Topic | What the agent does |
|---|---|
| Size | Works out the busy cores and peak memory, then states the size and the reason |
| Setup | Builds once, saves a snapshot, and starts later boxes from it |
| Gaps | Suspends the box when no command runs on it |
| Splitting | Adds boxes only when each share runs much longer than its setup |
| Cleanup | Copies the results out, deletes temporary boxes, and reports the cost |

To apply the skill to all work, add this line to your `AGENTS.md` or `CLAUDE.md`:

```text
Load the instabox-efficiency skill before you create, fork or resize an instabox box.
```

## Audit

The skill includes a script that shows the cost of the month and the boxes that waste money. The script only reads. It needs Python 3 and a signed-in instabox CLI. From a clone of this repository, run:

```sh
python3 skills/instabox-efficiency/scripts/audit.py
```

This example shows the format. The names and numbers are invented.

```text
This month: $41.20   credits left: $58.80
  cores and memory  $38.90
  disk              $2.30
  GPU               $0.00
  volume            $0.00
  egress            $0.00
Disk: 340 GiB allocated, 1024 included, 0 billed now

Boxes: 2
  old-tests: suspended, still holds 120 GiB of disk; no delete deadline
  api-build: running with 16 cores: check `instabox metrics api-build`
```

To group the spend by box size and by name, add `--by-box` and set `INSTABOX_API_KEY`. The key needs only the `machines:read` scope.

## Prices

The prices in the skill are the list prices from 2026-12-29. The [instabox pricing page](https://instabox.sh/docs/account/pricing.md) has the current prices. This project is not affiliated with instabox.

## Development

```sh
python3 -m unittest discover -s tests
```

## License

[MIT](LICENSE)

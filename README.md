# wunderground-pws

[![test](https://github.com/UpWorks/wunderground-pws/actions/workflows/test.yml/badge.svg)](https://github.com/UpWorks/wunderground-pws/actions/workflows/test.yml)
[![Release](https://img.shields.io/github/v/release/UpWorks/wunderground-pws?include_prereleases&sort=semver)](https://github.com/UpWorks/wunderground-pws/releases)
[![License: MIT](https://img.shields.io/github/license/UpWorks/wunderground-pws)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)](https://www.python.org/)
[![Dependencies: none](https://img.shields.io/badge/dependencies-none-brightgreen)](skills/wunderground-pws/scripts/wunderground-pws)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-spec%20valid-5A45FF)](https://agentskills.io)
[![Claude Code plugin](https://img.shields.io/badge/Claude%20Code-plugin-D97757)](#install)

Your **Weather Underground personal weather station** in Claude Code and other agents that use
[Agent Skills](https://agentskills.io). Ask "how much rain did we get this week?", "what's it doing
outside?" or "will it rain tomorrow?" and the agent reads your station through **The Weather Company's official PWS API**.

- **Read-only.** The API has no write calls, and the skill makes none.
- **Official API only.** `api.weather.com/v2/pws`, no scraping.
- **Your key stays yours.** From the `WU_API_KEY` variable or macOS Keychain, never on a command line, and redacted from every error.
- **No dependencies.** Python 3.10+ standard library. 20 offline tests run in CI.

> **Status: beta.** Works on the author's station daily; feedback from other stations is welcome in
> [Issues](https://github.com/UpWorks/wunderground-pws/issues).

> **Who can use it:** since 2018, Weather Underground API keys go only to owners of an active station
> that uploads to Weather Underground. If you have a station, your key is free.

## Commands

| Command | What it does |
|---|---|
| `check` | Confirms your key and station work |
| `current` | Latest observation: temp, feels-like, humidity, dew point, wind, pressure, rain today, UV, solar |
| `daily` | Daily summaries for the last 7 days |
| `hourly` | Hourly records for the last 7 days |
| `history --start YYYY-MM-DD [--end YYYY-MM-DD] [--hourly]` | Past dates, up to 31 days per request |
| `forecast [--days N] [--at LAT,LON]` | 5-day forecast (day and night) at your station, included with the same key |

Options: `--units e|m|h|s`, `--json`, `--station ID`. Exit codes: 0 ok, 1 no data, 2 key/config, 3 network.

```
$ scripts/wunderground-pws daily
2026-06-01  62.0°F–81.3°F avg 71.2°F  hum 68.0%  gust 14.8 mph  rain 0.0 in
2026-06-02  60.4°F–77.9°F avg 68.5°F  hum 74.5%  gust 21.0 mph  rain 0.42 in
```

## Install

**Claude Code plugin**
```
/plugin marketplace add UpWorks/wunderground-pws
/plugin install wunderground-pws@wunderground-pws
```

**Plain Agent Skill** (Claude Code, or any agent that reads `SKILL.md` folders): copy
`skills/wunderground-pws/` into `~/.claude/skills/` (personal) or `.claude/skills/` (one project).

## Setup

1. **API key:** on wunderground.com, open **My Profile → API Keys** and generate one.
   This is *not* the **Key** on the **Devices** tab; that one is your station's upload password,
   so keep it private.
2. **Store it:**
   - macOS: `security add-generic-password -s wunderground-pws -a default -w` (it prompts for the key)
   - anywhere: `export WU_API_KEY=...`, loaded from a secrets manager or a file only you can read
3. **Station ID:** set `WU_STATION_ID` (e.g. `KMAHANOV10`, shown on your station's page), or put it
   on the first line of `skills/wunderground-pws/station.conf`, which git ignores.
4. **Check:** `skills/wunderground-pws/scripts/wunderground-pws check`

Never paste your key into a chat with an AI agent.

## Notes

- The Weather Company publishes no rate limit for contributor keys (third parties report about
  1,500 calls a day). The skill calls the API only when asked.
- Pressure is whatever your station reports, which may be station pressure rather than sea-level.
- API reference and status codes: [`skills/wunderground-pws/references/REFERENCE.md`](skills/wunderground-pws/references/REFERENCE.md).

## Tests

```
cd skills/wunderground-pws && python3 -m unittest discover -s tests
```

## Not affiliated

Not affiliated with or endorsed by The Weather Company or Weather Underground. "Weather Underground"
is their trademark, used here only to describe what the tool connects to.

## License

[MIT](LICENSE)

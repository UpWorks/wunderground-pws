# wunderground-pws reference

## Getting a key
Weather Underground closed its public API in 2018. Since then, free API keys go only to owners of a
registered station that actively uploads data. Sign in at wunderground.com, open **My Profile → API Keys**,
and generate a key. The **Key** shown on the **Devices** tab is different: it's the station's upload
password. Don't use it here, and don't share it (anyone with it can post readings to your station).

Store the API key:
- macOS: `security add-generic-password -s wunderground-pws -a default -w` (prompts, so it stays out of shell history)
- elsewhere: `export WU_API_KEY=...` from a secrets manager or a file only you can read

## API (The Weather Company, PWS v2)
Official docs are Google Docs behind The Weather Company's short links (read 2026-12-08):
current twcapi.co/v2PWSO · 7-day daily twcapi.co/v2PWSDS · 7-day hourly twcapi.co/v2PWSRHHH ·
history twcapi.co/v2PWSH · common usage guide twcapi.co/APICUG.

| Command | Path | Records key |
|---|---|---|
| current, check | `/v2/pws/observations/current` | `observations` |
| daily | `/v2/pws/dailysummary/7day` | `summaries` |
| hourly | `/v2/pws/observations/hourly/7day` | `observations` |
| history | `/v2/pws/history/daily` or `/hourly`, with `date` or `startDate`+`endDate` (YYYYMMDD, ≤31 days) | `observations` / `summaries` |

- Parameters: `stationId`, `format=json`, `units` (e/m/h/s), `apiKey`, `numericPrecision=decimal`.
- Measurements sit in a unit object: `imperial`, `metric`, `uk_hybrid` or `metric_si`.
- `Accept-Encoding: gzip` is required; HTTPS only.
- Status codes: 204 no data (empty body), 400 bad parameter, 401/403 key, 404 not found, 5xx server.
- The docs say "Attribution Required: NO". **No rate limit is published**; third parties report about
  1,500 calls a day and 30 a minute for contributor keys (unconfirmed). Call on demand.
- The vendor puts the key in the query string, so the tool redacts `apiKey=` from every error.

### Forecast (v3)
`/v3/wx/forecast/daily/5day` with `geocode=LAT,LON` (rounded to 2 decimals, about 1 km), `units`, `language=en-US`.
Listed in the contributor index as included with PWS keys. Day-level arrays (`temperatureMax/Min`, `narrative`,
`qpf`, sun and moon times) plus `daypart[0]` with two entries per day (`daypartName`, `temperature`,
`precipChance`, `qpf`, `precipType`, `wxPhraseLong`, `windPhrase`, `thunderCategory`, ...). After about 3 pm
local time, today's day part is `null`; the tool skips nulls. Without `--at`, the tool first reads the
station's `lat`/`lon` from `observations/current`.

## Testing
Offline, with fake HTTP and Keychain, from this folder: `python3 -m unittest discover -s tests` (20 tests).

## Troubleshooting
- Exit 2, HTTP 401/403: key wrong or revoked. Generate a new one and store it again (`security add-generic-password -U ...` updates).
- Exit 2, HTTP 404: check the station ID.
- Exit 1 on `current`: the station hasn't reported in 60 minutes. Check the console or uploader.

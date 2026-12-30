# Pakistan Gas Load Shedding

<img src="custom_components/pakistan_gas_schedule/brand/icon.png" width="128" alt="Pakistan Gas Load Shedding icon">

Unofficial Home Assistant integration for SNGPL and SSGC domestic gas **scheduled** supply. No account or meter credentials required. This does not measure gas pressure or control appliances. Never use these estimates to automatically operate gas valves, burners or heaters.

## Installation

1. Open **Marketplace** in Home Assistant and search for **Pakistan Gas Load Shedding**.
2. Install the integration and restart Home Assistant.
3. Go to **Settings → Devices & services → Add integration** and select **Pakistan Gas Load Shedding**.
4. Choose **SNGPL** or **SSGC**, enter your city and optionally your neighbourhood, then submit. Repeat steps 3 and 4 for each additional location.

### Manual installation

If you prefer to install manually, copy the `custom_components/pakistan_gas_schedule` folder into your Home Assistant configuration directory’s `custom_components/` folder. Restart Home Assistant and follow steps 3 and 4 above.

## Schedule options

Open **Configure** for the location you want to change. Clear **Manual supply windows** to resume the bundled or cached schedule. Clear the **Reviewed schedule JSON feed URL** to stop feed downloads. Save to apply your changes.

## Initial data (28 December 2026)

SNGPL (Punjab, KP, Islamabad, AJK) and SSGC (Sindh, Balochistan): 06:30–09:00, 12:00–14:30, 18:00–21:00, eight scheduled hours daily. Pakistan Standard Time (Asia/Karachi), regardless of HA timezone. Start inclusive/end exclusive.

Sources: [SNGPL corporate briefing, page 15](https://www.sngpl.com.pk/download/FinalSNGPLCorporateBriefing2026.pdf); [SSGC announcement reported by Express Tribune](https://tribune.com.pk/story/2638606/ssgc-announces-winter-gas-supply-timings-for-consumers). Initial effective date 4 November 2026. March 1, 2027 is a review reminder, not official expiry. City and area are labels, not verified street-level schedules. If an area differs, use the manual override in Configure. The same provider-wide default is used across its region.

## Entities

Each location has its own device, with scheduled gas supply binary sensor, next scheduled supply and closure timestamps, daily supply hours, supply windows, source, effective date, last check, last validated feed update, website and feed status, review and update problem binary sensors, and a supply calendar. HA generates entity IDs from device and entity names. Schedule state is recomputed approximately every minute.

## Online checks and fallback

Once every 24 hours including failed checks, the integration attempts to inspect links on the utility homepage for schedule-related notices. Changed matching links after the first baseline raise a persistent review notification; it does **not** interpret arbitrary articles, PDFs or social images, discover all notices, or detect changed content at the same URL. HTTP redirects are not followed. A homepage with no matching links is reported as such, not proof that timings are unchanged. The official site may be inaccessible.

Optional reviewed JSON feed: configure a trusted HTTPS URL in integration options. Use `https://raw.githubusercontent.com/yousaf465/Ha-Pakistan-gas-schedule/main/data/schedule_updates.json` for this repository’s reviewed feed. It is a maintainer-reviewed feed, not an official utility API. The bundled sample contains the initial record for each provider. Maintainers must verify official notices, increase revision, preserve the applicable current record until replacement takes effect, and update source and effective/review dates. Schema 1 requires provider, integer revision, effective_date, review_date, windows, source. New active records are adopted on a successful daily check; future records are not applied early; stale and conflicting records are rejected. There is no guarantee that a feed will be maintained. Local storage preserves validated data and last attempted check across restarts. No remote code execution. If the internet fails, the last accepted record remains active, or the bundled default if none. A persistent notification and diagnostic entities identify failures. Changes to notice links and review dates require human review; review pending is intentionally sticky until the entry is removed or a manual override is applied.

To override locally, enter e.g. `06:00-09:00,12:00-14:00,18:00-21:00`. Overnight intervals supported, `all` for 24-hour supply, `none` for no scheduled supply. Empty field returns to automatic/bundled data. Manual override pauses remote checks. Disabling automatic checks keeps the stored schedule. No street-level API was verified.

## Development status

Version 0.1.2. [Home Assistant Core 2026.11.0 runtime tests](https://github.com/yousaf465/Ha-Pakistan-gas-schedule/actions/runs/52507376038/job/162444210437) passed for SNGPL and SSGC. The tests load each integration entry, change and clear both optional fields using Home Assistant’s flow managers, verify sensor states, reload and unload. Network checks are disabled in these tests. Browser interaction and live utility websites are outside their scope. GitHub Actions also runs schedule unit tests, Hassfest and HACS validation. Unofficial, unaffiliated with either gas company.

License: Apache-2.0.

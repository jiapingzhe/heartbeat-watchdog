# heartbeat-watchdog

A tiny, dependency-free watchdog for long-running processes that touch a
heartbeat file: chat bridges, bots, sync daemons, home servers.

The problem it solves: a cron job that checks "is it still alive?" every
five minutes will happily send you the same "it's down" alert 288 times a
day. This tool remembers the previous status and only reports
*transitions* — the moment it goes stale, and the moment it recovers.
Silence means nothing new happened.

## Usage

Your process touches a file periodically:

```bash
# in your daemon, every minute or so:
touch /run/my-bridge/heartbeat
```

Cron checks it:

```cron
*/5 * * * * heartbeat-watchdog /run/my-bridge/heartbeat \
  --max-age 1800 \
  --state ~/.local/state/my-bridge-watchdog.json \
  --disable-flag ~/.local/state/my-bridge-watchdog-off \
  --transition-only
```

Output appears only on change:

```text
went_stale: heartbeat stale (1920s old, limit 1800s)
recovered: heartbeat fresh (12s old)
```

Exit codes: `0` ok/disabled, `1` stale/missing, `2` usage error, so it
also works in shell scripts and systemd units. Add `--json` for machine
readable output.

Intentional maintenance? Create the disable flag file and checks stay
quiet until you remove it.

## Install

```bash
pip install git+https://github.com/jiapingzhe/heartbeat-watchdog.git
# or, from a checkout:
pip install .
```

Requires Python 3.10+. No runtime dependencies.

## Library use

```python
from heartbeat_watchdog.core import check_heartbeat

result = check_heartbeat(
    "/run/my-bridge/heartbeat",
    max_age_seconds=1800,
    state_path="~/.local/state/watchdog.json",
)
if result.transition:
    notify(result.message)
```

## Development

```bash
python -m pytest
```

## License

MIT

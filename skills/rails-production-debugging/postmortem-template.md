# Incident note: <title>

- **Date / duration:** (with time zone, say which)
- **Severity:** (users affected, revenue/data impact)
- **Detected by:** alert / customer report / monitoring
- **Status:** mitigated / fixed / monitoring

## Timeline
| Time | Event |
|---|---|
| | deploy / change that preceded |
| | first symptom |
| | detection |
| | mitigation |
| | fix deployed |

## Root cause
Plain language, one paragraph. Link the commit and the Sentry issue.

## Why it wasn't caught
Test gap, review gap, monitoring gap, environment difference.

## Fix
What shipped (PR link). Data repair performed (script, rows affected, approved by).

## Prevention (each item has an owner and a date)
- [ ] Regression test
- [ ] Alert / dashboard
- [ ] Database constraint or validation
- [ ] Process change (checklist, feature flag, canary)

---
name: rails-kamal-deploy
description: Deploy a Rails app with Kamal 2 - config/deploy.yml, secrets, kamal-proxy and SSL, health checks, accessories (Postgres, Redis), job hosts, zero-downtime releases, rollbacks, and common failure fixes. Use when setting up Kamal for the first time, fixing a failed deploy, adding workers or accessories, or planning a rollback.
---

# Kamal 2 deploys for Rails

Kamal builds your Docker image, pushes it to a registry, and runs it on your servers behind **kamal-proxy** with zero-downtime swaps. Rails 8 generates `config/deploy.yml`, `.kamal/secrets`, a production `Dockerfile` (with Thruster), and the `/up` health endpoint. Read the project's existing `config/deploy.yml` before changing anything and verify keys against https://kamal-deploy.org/docs/ for the installed version (`kamal version`).

## First-time setup
1. Prereqs: a server reachable by SSH key (Ubuntu LTS is the common choice), a container registry (Docker Hub, GHCR, or similar) with a token, DNS A record pointing at the server for the app host.
2. `deploy.yml` minimal shape:
[deploy-yml-template.yml](deploy-yml-template.yml) has an annotated version with a job host and Postgres accessory.
3. Secrets go in `.kamal/secrets` (never committed values): reference env vars or a password manager; e.g. `KAMAL_REGISTRY_PASSWORD=$KAMAL_REGISTRY_PASSWORD` and `RAILS_MASTER_KEY=$(cat config/master.key)`. Make sure `.kamal/secrets` contains **no literal secrets** if it is committed. List the secret names under `env.secret` in `deploy.yml`.
4. `kamal setup` (installs Docker on the host, boots accessories, deploys). Later releases use `kamal deploy`.
5. Verify: `kamal app details`, `kamal proxy logs`, `curl -I https://yourdomain/up`.

## Config essentials
- `service`, `image` (registry path), `servers: web: [ip]` and optionally `job:` with `cmd: bin/jobs` (Solid Queue) or `cmd: bundle exec sidekiq`.
- `proxy:` with `ssl: true` (Let's Encrypt, requires port 80/443 open and DNS pointing at the host) and `host: example.com`. `app_port` defaults to 80 (Thruster listens on 80 in Rails 8's Dockerfile; set `app_port: 3000` if running Puma directly). `healthcheck: { path: /up, interval: 3, timeout: 3 }` must return 200 only when the app is truly ready.
- `registry:` server/username and `password: [KAMAL_REGISTRY_PASSWORD]`.
- `env:` `clear:` for non-secret values (`RAILS_ENV` is already production; `SOLID_QUEUE_IN_PUMA: true` for single-box), `secret:` names for sensitive ones.
- `builder: arch: amd64` (match the server arch; building on an Apple Silicon Mac for an amd64 server needs this or a remote builder). A `remote:` builder or CI-based deploy avoids slow cross-arch builds.
- `volumes:` for SQLite/Active Storage disk (`"app_storage:/rails/storage"`); persist data **outside** the container. Back it up.
- `accessories:` for Postgres/Redis/etc. (own image, host, port bound to a private interface, `directories:` for data, env secrets). The official `postgres:18` image changed its data path (`PGDATA=/var/lib/postgresql/18/docker`, mount `/var/lib/postgresql`); don't bump a Postgres major by editing the image tag on an existing volume. For production-critical databases prefer a managed DB (RDS, Neon, Supabase, DigitalOcean Managed) over an accessory; if you use an accessory, schedule backups and test restores.
- Multiple apps on one host work behind one proxy by distinct hosts.

## Deploy day routine
1. Tests green on main, migrations reviewed (rails-safe-migrations).
2. `kamal deploy` (runs `bin/rails db:prepare` via the Docker entrypoint in Rails 8; pre-deploy hook at `.kamal/hooks/pre-deploy` can run extra checks).
3. Watch: `kamal app logs -f`, error tracker, health endpoint.
4. Rollback if bad: `kamal rollback <previous_version>` (list with `kamal app containers` / `kamal app version`). Rollback does **not** undo database migrations: ship backward-compatible migrations so the previous image still works.

## Useful commands
```bash
kamal deploy                    # build, push, boot new containers, swap, remove old
kamal deploy -d staging         # with config/deploy.staging.yml
kamal app logs -f               # tail
kamal app exec -i --reuse "bin/rails console"      # console in running container
kamal app exec "bin/rails db:migrate:status"
kamal accessory reboot db       # restart an accessory
kamal proxy logs                # TLS / routing problems
kamal lock status|release       # a crashed deploy can leave the deploy lock
kamal app boot / stop / remove
kamal audit                     # recent deploy log
kamal secrets print             # inspect resolved secrets (careful: prints values)
```
Aliases in `deploy.yml` (`aliases: { console: app exec -i --reuse "bin/rails console", logs: app logs -f }`) give you `bin/kamal console`.

## Troubleshooting
| Symptom | Likely cause / fix |
|---|---|
| Health check fails, new container removed | App crashes on boot (read `kamal app logs` for the failed container), missing `RAILS_MASTER_KEY`/secret, DB unreachable, wrong `app_port`, `/up` route removed, `config.force_ssl` redirecting the internal check (Rails 8 excludes `/up` with `config.ssl_options` + `assume_ssl`: verify `config.assume_ssl = true` behind the proxy) |
| Let's Encrypt cert fails | DNS not pointing at the host yet, ports 80/443 closed, Cloudflare proxy in the way (use "DNS only" or Full mode appropriately) |
| Build works locally, fails on server arch | set `builder.arch` / use remote builder |
| `Unauthorized` pushing image | registry username/token; token needs write scope |
| Deploy hangs on lock | `kamal lock release` after confirming no deploy is running |
| Old assets 404 during deploy | asset bridging (`asset_path` in deploy.yml) so old and new asset fingerprints coexist |
| Jobs stop after deploy | the job role is missing; Solid Queue not started (`SOLID_QUEUE_IN_PUMA` or a `job` server running `bin/jobs`) |
| Disk full | prune: `kamal prune all`, old images/containers on the host |

## Safety rules
- Don't run `kamal remove`, `kamal accessory remove`, or anything that deletes volumes/data without explicit user confirmation and a verified backup.
- Never print or commit secrets; `kamal secrets print` output stays in the terminal.
- Production deploys are run by the human (or CI with protected environment); propose the command and its expected effect rather than running a deploy yourself unless asked.

## Language of the output
- **Language:** write the whole output, headings and labels included, in the user's language; translate the template headings. Keep the emoji severity markers (🔴 🟡 🟢 💬 👍) and code, file paths and identifiers unchanged.

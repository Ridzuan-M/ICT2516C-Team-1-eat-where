# Deployment (CI/CD to AWS EC2)

Continuous Deployment is handled by the **deploy job** in
[.github/workflows/main.yml](../.github/workflows/main.yml). It runs only after
the lean verification checks pass. On every push to `main` (and on manual
trigger), GitHub Actions connects to the EC2 VM over SSH and updates the running
stack:

```
push to main → GitHub Actions → SSH into EC2 → git pull → docker compose up -d --build
```

## CD process overview

1. A PR is merged to `main` (the heavy `dev` gate already passed; the lean
   `main` checks — lint, tests, Gitleaks, Trivy — must also pass).
2. The `deploy` job starts in the `production` GitHub Environment.
3. It SSHes into the VM, fast-forwards the repo to `origin/main`, rebuilds the
   images, and restarts the containers using the **production** compose file
   (`docker-compose.yml` only — the DB port is never exposed).
4. Old images are pruned and the container status is printed to the run log.

The VM's `.env` (secrets) lives only on the VM and is never read or written by
the workflow.

## One-time setup

### A. Generate two SSH keys

There are **two independent SSH connections**, each with its own key:

1. **GitHub Actions → VM** — lets the CI runner log in to deploy.
   ```bash
   ssh-keygen -t ed25519 -C "eatwhere-deploy" -f eatwhere_deploy -N ""
   # eatwhere_deploy (private, goes into a GitHub secret)
   # eatwhere_deploy.pub (public, goes into the VM's authorized_keys)
   ```
2. **VM → GitHub** (only if the repo is **private**) — lets the VM `git pull`.
   Generate a key *on the VM* and add the public half to the repo as a
   **read-only deploy key** (GitHub → repo **Settings → Deploy keys → Add**):
   ```bash
   # on the VM
   ssh-keygen -t ed25519 -C "eatwhere-vm-readonly" -f ~/.ssh/id_ed25519 -N ""
   cat ~/.ssh/id_ed25519.pub   # paste into GitHub Deploy keys (read-only)
   ```

### B. Authorise the Actions key + install Docker on the VM

```bash
# Install Docker + Compose plugin (Ubuntu example)
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-plugin
sudo usermod -aG docker "$USER"   # re-login after this

# Authorise the GitHub Actions deploy key
echo "<contents of eatwhere_deploy.pub>" >> ~/.ssh/authorized_keys
```

Open ports **22, 80, 443** in the AWS Security Group **and** UFW.

### C. Bootstrap the VM (one idempotent command)

`scripts/bootstrap.sh` is safe to run repeatedly. It installs nothing secret: it
clones the repo (if needed), checks that `.env` exists, and starts the stack.

```bash
# Clone the repo, create the secrets file, then bootstrap.
git clone <your-repo-git-url> /srv/eat-where && cd /srv/eat-where
cp .env.example .env && nano .env          # create real secrets (never committed)
./scripts/bootstrap.sh
```

If `.env` is missing, the script stops with instructions instead of starting a
broken stack — secrets are the one thing it will never auto-create (SR-10).

Then issue a trusted TLS cert (see
[DEVELOPMENT.md](DEVELOPMENT.md#https--tls-certificates)):

```bash
./scripts/issue-cert.sh you@example.com
```

### D. Add GitHub repository secrets

Repo → **Settings → Secrets and variables → Actions → New repository secret**:

| Secret | Value |
|--------|-------|
| `EC2_HOST` | The VM's public IP (or sslip.io hostname) |
| `EC2_USER` | The SSH login user (e.g. `ubuntu`) |
| `EC2_SSH_KEY` | Full contents of the **private** key `eatwhere_deploy` |

Scope them to the `production` environment if you want an approval gate:
**Settings → Environments → production → Required reviewers**.

## Triggering a deploy

- **Automatic:** merge/push to `main`.
- **Manual:** Actions tab → **Main — Verify & Deploy** → **Run workflow**.

The deploy step first checks the VM is bootstrapped (repo present at
`/srv/eat-where` and `.env` exists). If not, it fails with a clear message
pointing to `scripts/bootstrap.sh` rather than producing a cryptic error.

## Verifying / evidence (for D2)

- The Actions run log shows the SSH session, `git pull`, and `docker compose ps`
  output — this is the "auto-trigger to AWS VM" evidence.
- After a deploy, the live site updates at `https://<vm-host>`.

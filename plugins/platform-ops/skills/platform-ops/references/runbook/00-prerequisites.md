# 00 — Prerequisites and accounts

**Inputs:** `org.*`, `sonar.organization`, `infisical.siteUrl`,
`access.netbird.*`, `tls.*`, `observability.*`, `secrets.machineIdentityRef`.

Most of this step is done **by the user** (accounts, payments, credentials).
The agent lists what is missing and waits. Ask before creating anything.

## Do

### 1. GitHub organisation (user)

1. Create the org `${org.name}` (Free plan is enough).
2. Create the repo `platform` (public) and push this documentation to it.
3. Org settings → Code security: enable **secret scanning** and **push
   protection** for all repos (ADR 0013).

### 2. GitHub App `${org.automationApp.name}` (user, agent can prepare the form)

- Permissions (repository): **Contents: read & write**, **Actions: read &
  write**, **Metadata: read**. No webhook.
- Install on the org, for all repos (or `*-cd` repos + service repos).
- Store the **App ID** as org variable `AUTOMATION_APP_ID` and the **private
  key** as org secret `AUTOMATION_APP_PRIVATE_KEY`. Also put the key in
  Infisical at `${org.automationApp.privateKeyRef}` as the backup copy.

### 3. Infisical (user)

- Region `${infisical.siteUrl}`.
- Create project **`platform`**, environment `prod`. Folders: `/github`,
  `/netbird`, `/dns`, `/acme`, `/grafana-cloud`, `/telegram`.
- Create a **machine identity** `cluster-${cluster.name}` with **Universal
  Auth**, role *viewer* (read-only) on `platform` and on each project the
  cluster will host. Keep the client id/secret at
  `${secrets.machineIdentityRef}` (password manager — it cannot live in
  Infisical since it is the key *to* Infisical).

### 4. Netbird (user)

- Groups: `${access.netbird.peerGroup}`, plus your devices' group(s)
  `${access.netbird.allowedGroups}`.
- A **reusable setup key** that auto-assigns `${access.netbird.peerGroup}`,
  expiry ≤ 30 days → Infisical `${access.netbird.setupKeyRef}`.
- Access policies: see step 03.

### 5. DNS provider for DNS-01 (user) — depends on `${tls.dns01.provider}`

- `porkbun-webhook`: Porkbun → Account → API Access → create API key +
  secret; enable **API access on the domain** `mustapha.fyi`. Store both at
  `${tls.dns01.credentialsRef}` (`API_KEY`, `SECRET_API_KEY`).
- `route53`: create hosted zone `${dns.baseDomain}`; add its 4 NS records at
  Porkbun for `s` (sub-domain delegation); create an IAM user/role limited to
  `route53:ChangeResourceRecordSets` / `GetChange` / `ListHostedZonesByName`
  on that zone; store keys at `${tls.dns01.credentialsRef}`.

ACME e-mail → `${tls.acmeEmailRef}`.

### 6. Grafana Cloud (user) — if `observability.enabled`

- Free account, one stack. Create an **access policy token** with
  `metrics:write`, `logs:write` and note the Prometheus and Loki push URLs and
  user ids → Infisical `${observability.grafanaCloud.credentialsRef}`.

### 7. Telegram (user) — if `observability.alerting.channel == telegram`

- Create a bot with @BotFather → token; get the chat id of the chat/group
  that receives alerts → Infisical `${observability.alerting.telegramRef}`
  (`BOT_TOKEN`, `CHAT_ID`).

### 8. SonarCloud (user)

- Log in with GitHub, import org `${org.name}` as SonarCloud organisation
  `${sonar.organization}` (free plan, public projects).
- Create a token → GitHub org secret `SONAR_TOKEN`.

### 9. Admin laptop

`brew install kubectl helm yq jq gh infisical` and log in:
`gh auth login`, `infisical login` (region `${infisical.siteUrl}`).

## Verify

- `gh api orgs/${org.name} -q .login` returns the org name.
- `gh api orgs/${org.name}/installations -q '.installations[].app_slug'`
  lists the automation app.
- `gh variable list --org ${org.name}` shows `AUTOMATION_APP_ID`;
  `gh secret list --org ${org.name}` shows `AUTOMATION_APP_PRIVATE_KEY`,
  `SONAR_TOKEN`.
- In the Infisical dashboard (not the CLI, which prints values), the user
  confirms every folder of project `platform` holds the expected key names.
- The user confirms the machine identity credentials are stored.

## Undo

Accounts are kept. Revoke keys/tokens individually if needed.

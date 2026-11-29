# Deploy checklist: Streamlit Community Cloud (live demo)

Do the steps in order. Nothing here is automated, and the audit did not
deploy anything.

## 1. Before deploying (your laptop)

- [ ] `audit-fixes` is reviewed and merged into `main` (or deploy from `audit-fixes` for a dry run).
- [ ] `python -m pytest -q` passes on your laptop.
- [ ] MANUAL_TESTS.md M1, M3, M4 and M5 done with the real key; results noted.
- [ ] `git status` is clean and `.streamlit/secrets.toml` is NOT tracked
      (`git ls-files .streamlit` lists only `config.toml` and `secrets.example.toml`).

## 2. Anthropic Console: cap the money first

- [ ] Create a **separate API key just for the demo** (ideally in its own
      workspace), so it can be revoked after the demo without touching your
      other keys.
- [ ] Set a **spending limit** for that workspace / organization (Console:
      Settings, Limits). Suggested: $20 for the demo period. Rough costs: about
      $0.05 to $0.18 per sample check, up to about $0.30 for a 60-page contract,
      about $0.01 per Spanish translation. The app's own limits (10 checks per
      session, 100 per day) cap a bad day at about $30; the Console limit is the
      hard stop.
- [ ] Optional: an email alert at 50% of the limit.

## 3. Create the app

On https://share.streamlit.io: **Create app**, then deploy from GitHub.

| Setting | Value |
| --- | --- |
| Repository | `Deepikapriya9779/subcontract-risk-checker` |
| Branch | `main` (after merging `audit-fixes`) |
| Main file path | `app.py` |
| App URL | something neutral, e.g. `subcontract-risk-checker-demo` |
| Advanced settings, Python version | **3.13** (what the tests ran on). Do not pick a newer one than you tested. |

## 4. Secrets (Advanced settings, Secrets box)

Paste, with your real values (TOML; keep the quotes):

```toml
RISK_CHECKER_API_KEY = "sk-ant-...the demo key..."
APP_PASSWORD = "a-long-random-password"
# Optional:
# CLAUDE_MODEL = "claude-sonnet-5-5"
# MAX_CHECKS_PER_SESSION = "10"
# MAX_CHECKS_PER_DAY = "100"
```

- [ ] `APP_PASSWORD`: at least 16 random characters (e.g. four random words). Share it only with the audience, not in the same message as the link.
- [ ] Do not set `REQUIRE_PASSWORD = "false"`. On Community Cloud the app
      refuses to run without `APP_PASSWORD` ("This app is not set up yet"), so a
      forgotten password can never leave it open.
- [ ] No `secrets.toml` file is needed in the repository; Cloud uses this box.

## 5. First start and smoke test (on the deployed URL)

- [ ] The first build takes a few minutes (installing requirements). Watch
      "Manage app" logs for errors.
- [ ] The page shows the password screen and the not-legal-advice notice, and nothing else.
- [ ] A wrong password says "That password is not right." (after a 1 second pause).
- [ ] With the right password: **Use the sample contract**, **Check contract**.
      Expected as in MANUAL_TESTS.md M1. Note the time it took.
- [ ] Download the PDF report; open it.
- [ ] Switch to ES and back; switch Light / Dark / System. If the theme switch
      does nothing on Cloud, the Streamlit menu (top right, ⋮) still offers the
      theme; the app keeps working.
- [ ] Try it on your phone (390 px wide).
- [ ] Check the Anthropic Console usage moved by about one check.

## 6. Wake it up before the demo

Community Cloud puts apps to sleep after a while with no visitors.

- [ ] 15 to 30 minutes before the demo, open the URL. If it says the app is
      asleep, click the button to wake it and wait until the password screen shows.
- [ ] Enter the password and run the sample once, so everything is warm and
      you know the key, the network and the limits are fine.
- [ ] Keep that tab open.

## 7. During the demo

- Use the sample contract first; it is invented and safe to show.
- Do not click anything (theme, language, tabs) while a check is running: a
  click restarts the page and the check's result is lost (it still costs money
  and still counts against the limit). Wait for "Report ready".
- Do not upload a real client contract on screen unless you are allowed to share it.

## 8. Local backup (if Cloud or the network fails)

- [ ] On your laptop, with `.streamlit/secrets.toml` holding the key:
      `streamlit run app.py`. It runs at http://localhost:8501 without a
      password (local only).
- [ ] Before the demo, save a downloaded PDF report of the sample and a few
      screenshots of the report (Overview and All findings, EN and ES), in case
      there is no network at all.

## 9. After the demo

- [ ] In the Anthropic Console, revoke the demo key (or lower its limit).
- [ ] On Streamlit Cloud, delete the app or change `APP_PASSWORD` if the link was widely shared.

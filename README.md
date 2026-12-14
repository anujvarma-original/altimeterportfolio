# Altimeter portfolio monitor

Explore quarterly SEC 13F holdings, compare semiconductor and AI exposure, and filter large share changes. The bundled dataset runs from Q4 2023 through Q3 2026. Dashboard access requires no credentials. Email setup is below.

## Deploy to Streamlit Community Cloud

1. Extract the archive. Commit the extracted contents at the GitHub repository root, including the hidden directories. Keep streamlit_app.py and requirements.txt at the top level.
2. Sign in at https://share.streamlit.io and choose Create app. Select the repository and branch you pushed.
3. Use streamlit_app.py as the main file. Choose Python 3.12 under Advanced settings and deploy.
4. Select Q3 2026. The $100 million filter should show ten changes. Raising it to $500 million should show one.

## Run locally with Python 3.12

Run these commands in the project root on macOS or Linux.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python tests/smoke.py
.venv/bin/python -m streamlit run streamlit_app.py
```

On Windows use PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tests/smoke.py
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

## Update the data

Review data/methodology.txt before appending a snapshot to data/data.json. Update tracker.py for new securities, splits and exclusions. Run python tracker.py from the project root with the environment active. Review and commit the regenerated CSVs alongside the source changes. The sidebar threshold only affects the current session.

The GitHub Actions workflow checks CSV reproducibility and runs the app tests on pushes and pull requests. The dashboard reads bundled data. It does not poll EDGAR or deliver messages.

## Enable email alerts

1. Commit the extracted files, including .github/workflows/alerts.yml, to the default branch of the Streamlit repository. Enable GitHub Actions and allow the workflow to push data updates to that branch. The scheduled job needs write access. Branch protection may prevent this.
2. In GitHub Settings → Secrets and variables → Actions, add four repository secrets. SEC_USER_AGENT should identify your organization and contact email, e.g. Example Research analyst@example.org. SMTP_USER is the sending email address. SMTP_PASSWORD is its SMTP app password. ALERT_TO is one recipient email address. Keep these out of source control.
3. Under Variables, optionally set ALERT_MILLIONS to a whole number (default 100) and SMTP_HOST (default smtp.gmail.com, implicit TLS port 465). Use a provider supporting this authentication method.
4. Under Actions → Altimeter filing alerts → Run workflow, leave test_email checked for one sample. Uncheck to run the normal SEC check immediately. Scheduled checks run at 01:23, 13:23, 17:23 and 21:23 UTC Monday through Saturday. Check Actions for failures. The first normal check skips existing snapshots. Run python monitor.py --preview for an offline preview.

The job compares consecutive original filings by CUSIP, validates SEC row and value totals and sends one digest per qualifying quarter. Amendments trigger separate manual review notices. Reconcile amendments manually before relying on subsequent comparisons. New companies default to Other unless mapped. Review splits, identifiers, warrants and classifications. Only the historical NVIDIA split is adjusted automatically. The dashboard slider and static alerts.csv do not control email. A successful push records progress. Failed pushes or interruptions after sending may repeat a message on retry. Run normal checks through Actions because local runs write data before delivery. The dashboard remains usable without the job.

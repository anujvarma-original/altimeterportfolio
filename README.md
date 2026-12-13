# Altimeter portfolio monitor

Explore quarterly SEC 13F holdings, compare semiconductor and AI exposure, and filter large share changes. The bundled dataset runs from Q4 2023 through Q3 2026. No credentials are required.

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

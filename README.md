# AI Semiconductor Tracker

An open-source Streamlit dashboard for exploring four publicly traded companies involved in AI compute and data-center infrastructure:

- **NVIDIA (NVDA)**
- **TSMC (TSM)**
- **Broadcom (AVGO)**
- **Arista Networks (ANET)**

## Features

- Latest available price snapshot and daily percentage change
- Historical performance comparison, indexed to 100 at the start of the selected period
- Basic company profile information
- Selectable historical periods
- Cached data requests to reduce repeated calls

## Run locally

1. Install Python 3.10 or newer.
2. Clone this repository or download its files.
3. Open a terminal in the project folder.
4. Create and activate a virtual environment:

   **macOS / Linux**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

   **Windows**
   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

5. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

6. Start the dashboard:

   ```bash
   streamlit run app.py
   ```

## Data and limitations

Market and company information is retrieved through `yfinance`, which accesses Yahoo Finance data. Availability, accuracy, timing, and coverage are not guaranteed. Some fields may be missing, and data may be delayed. Do not use this project as the sole basis for investment decisions.

This is an educational software project, not investment advice. It is not affiliated with NVIDIA, TSMC, Broadcom, Arista Networks, Yahoo, or Streamlit.

## Roadmap

- [ ] Add revenue, operating margin, and earnings history
- [ ] Add valuation metrics with clear definitions and timestamps
- [ ] Add downloadable CSV exports
- [ ] Add a portfolio contribution simulator
- [ ] Add automated tests and data-quality checks

## License

MIT. See [LICENSE](LICENSE).

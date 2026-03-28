# Earnings

Extract SEC earnings reports, press releases, and call transcripts for any US-listed stock ticker. Uses free public EDGAR APIs — no API key required.

## Install

```bash
pip install earnings
```

Or install from source:

```bash
git clone https://github.com/your-repo/earnings.git
cd earnings
pip install -e .
```

## Usage

```bash
# Extract earnings for a ticker
earnings AAPL

# Specify form types
earnings AAPL --forms 10-K 10-Q

# Limit years of history
earnings TSLA --years 1

# Include transcripts
earnings MSFT --transcript

# Custom output directory
earnings GOOGL --output ./reports

# List filings only (skip download)
earnings SATL --no-download
```

### Options

- `--forms` — SEC form types to include (default: 10-K 10-Q 20-F 40-F 6-K 8-K)
- `--years` — Years of history to search (default: 3)
- `-o, --output` — Output directory (default: ./sec_output)
- `--transcript` — Also search EFTS for earnings-call transcripts
- `--no-download` — List filings only, skip text download
- `--max-filings` — Max filings to process (default: 20)
- `--user-agent` — Override the User-Agent sent to SEC
- `--version` — Display application version

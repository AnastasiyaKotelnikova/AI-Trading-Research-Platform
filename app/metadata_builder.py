import pandas as pd


def build_metadata():

    # NASDAQ securities
    nasdaq = pd.read_csv(
        "data/universe/nasdaqlisted.txt",
        sep="|",
        dtype=str,
        keep_default_na=False
    )

    nasdaq = nasdaq[
        [
            "Symbol",
            "Security Name",
            "Market Category",
            "ETF",
            "Test Issue"
        ]
    ]

    nasdaq["Exchange"] = "NASDAQ"


    # NYSE / AMEX / other listed
    other = pd.read_csv(
        "data/universe/otherlisted.txt",
        sep="|",
        dtype=str,
        keep_default_na=False
    )

    other = other[
        [
            "ACT Symbol",
            "Security Name",
            "Exchange",
            "ETF",
            "Test Issue"
        ]
    ]

    other = other.rename(
        columns={
            "ACT Symbol": "Symbol"
        }
    )


    # Combine
    df = pd.concat(
        [nasdaq, other],
        ignore_index=True
    )


    # Clean
    df["Symbol"] = df["Symbol"].astype(str).str.strip()

    df = df.drop_duplicates(
        subset=["Symbol"]
    )


    # Remove obvious non-symbol rows from NASDAQ files
    df = df[
        ~df["Symbol"].isin(["Symbol"])
    ]


    # Save
    output = "data/universe/symbol_metadata.csv"

    df.to_csv(
        output,
        index=False
    )


    print("Metadata created")
    print("Total symbols:", len(df))
    print("Saved:", output)


if __name__ == "__main__":
    build_metadata()

def parse_research_directory(source_bytes, *, directory):
    """Read original Nasdaq Trader directory bytes without scanner side effects.

    Preserve every source row, including exclusions, duplicates and the raw
    symbol/exchange labels. The footer is a declared wall-clock timestamp, not
    independently authenticated capture time or an inferred UTC timestamp.
    """
    import csv
    from datetime import datetime
    from hashlib import sha256
    import io
    import re

    if directory not in {"nasdaq", "other"} or type(source_bytes) is not bytes:
        raise ValueError("Original Nasdaq directory bytes and kind required")
    lines = source_bytes.decode("utf-8-sig").splitlines()
    while lines and not lines[-1].strip():
        lines.pop()
    if len(lines) < 3 or not lines[-1].startswith("File Creation Time:"):
        raise ValueError("Missing Nasdaq directory generation footer")
    footer = lines[-1].split("|", 1)[0]
    match = re.fullmatch(r"File Creation Time:\s*(\d{10}):?(\d{2})", footer)
    if match is None:
        raise ValueError("Invalid Nasdaq directory generation timestamp")
    declared = datetime.strptime(match[1] + match[2], "%m%d%Y%H%M")
    if any(line.startswith("File Creation Time:") for line in lines[:-1]):
        raise ValueError("Unexpected intermediate directory footer")

    reader = csv.DictReader(io.StringIO("\n".join(lines[:-1])), delimiter="|")
    symbol_key = "Symbol" if directory == "nasdaq" else "ACT Symbol"
    required = {symbol_key, "Security Name", "ETF", "Test Issue"}
    if directory == "other":
        required.add("Exchange")
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)) or not required <= set(fields):
        raise ValueError("Incomplete or ambiguous Nasdaq directory header")

    records = []
    for ordinal, row in enumerate(reader, 1):
        if None in row or any(value is None for value in row.values()):
            raise ValueError("Malformed Nasdaq directory row")
        if row["ETF"] not in {"Y", "N"} or row["Test Issue"] not in {"Y", "N"}:
            raise ValueError("Invalid directory ETF or test-issue flag")
        exchange_code = "NASDAQ" if directory == "nasdaq" else row["Exchange"]
        # O6 allowlist only; preserve all other original exchange codes.
        exchange = "NASDAQ" if directory == "nasdaq" else (
            "NYSE" if exchange_code == "N" else None
        )
        records.append({
            "directory": directory, "source_row": ordinal,
            "symbol": row[symbol_key], "security_name": row["Security Name"],
            "source_exchange_code": exchange_code, "exchange": exchange,
            "etf": row["ETF"], "test_issue": row["Test Issue"],
            "nasdaq_symbol": row.get("Nasdaq Symbol"),
            "cqs_symbol": row.get("CQS Symbol"),
        })
    if not records:
        raise ValueError("Empty Nasdaq directory source")
    return {
        "directory": directory, "source_fingerprint": sha256(source_bytes).hexdigest(),
        "declared_generation": declared.isoformat(),
        "declared_generation_date": declared.date().isoformat(),
        "declared_generation_timezone_verified": False,
        "rows": records,
    }

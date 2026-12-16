"""Download the data for Figure 1 of Oyegoke and Willems (2026) and write data/monthly.csv."""
import io
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
START, END = "1992-01", "2025-12"
UA = {"User-Agent": "OyegokeWillemsFig1-replication"}  # EBP and Yahoo reject Python's default

SP_GDP = "https://www.spglobal.com/content/dam/spglobal/mi/en/documents/products/MI_0926_SEPT_US-Monthly-GDP-History-Data.xlsx"
BS_MPS = "https://www.frbsf.org/wp-content/uploads/monetary-policy-surprises-data.xlsx"
WU_XIA = "https://drive.google.com/uc?export=download&id=109fQe6lhHMcmZGAtno0V6gQvkFBlFvtr"
EBP = "https://www.federalreserve.gov/econres/notes/feds-notes/ebp_csv.csv"
GSPC = "https://query1.finance.yahoo.com/v8/finance/chart/%5EGSPC?interval=1mo&period1=631152000&period2=1798000000"


def fred(code):
    df = pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}")
    s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").values, index=pd.to_datetime(df.iloc[:, 0]))
    return s.groupby(s.index.to_period("M")).mean()  # weekly MORTGAGE15US -> monthly average


def sp_gdp():
    # spglobal.com answers scripted requests with 403; if so, download the file by hand into raw/
    try:
        src = io.BytesIO(urllib.request.urlopen(urllib.request.Request(SP_GDP, headers=UA), timeout=60).read())
    except Exception:
        src = ROOT / "raw" / SP_GDP.rsplit("/", 1)[1]
        if not src.exists():
            raise SystemExit(f"Download {SP_GDP}\ninto {src}")
    df = pd.read_excel(src, "Data", header=None, skiprows=1).iloc[:, [0, 2]].dropna()
    df["date"] = pd.to_datetime(df[0].str.replace(" - ", " ").str[:8], format="%Y %b", errors="coerce")
    df = df.dropna(subset=["date"])
    s = pd.Series(df[2].astype(float).values, index=pd.PeriodIndex(df["date"], freq="M"))
    return s[~s.index.duplicated()]  # the file's last row is mislabelled "2027 - July"


def bauer_swanson():
    m = pd.read_excel(BS_MPS, "Monthly (update 2023)")
    idx = pd.PeriodIndex(pd.to_datetime(dict(year=m.Year, month=m.Month, day=1)), freq="M")
    return pd.Series(m["MPS_ORTH"].values, index=idx)


def wu_xia():
    df = pd.read_excel(WU_XIA, header=None)
    idx = pd.PeriodIndex(pd.to_datetime(df[0].astype(int).astype(str), format="%Y%m"), freq="M")
    return pd.Series(df[1].values, index=idx)


def ebp():
    df = pd.read_csv(EBP, storage_options=UA)
    return pd.Series(df["ebp"].values, index=pd.PeriodIndex(pd.to_datetime(df["date"]), freq="M"))


def sp500():
    with urllib.request.urlopen(urllib.request.Request(GSPC, headers=UA), timeout=60) as r:
        res = json.load(r)["chart"]["result"][0]
    ts = pd.to_datetime(res["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)
    s = pd.Series(res["indicators"]["quote"][0]["close"], index=ts.to_period("M"), dtype="float64")
    return s[~s.index.duplicated(keep="last")]  # month-end close


def main():
    F = {c: fred(c) for c in ["PCEPI", "UNRATE", "FEDFUNDS", "INDPRO", "MCOILBRENTEU", "CPIAUCNS",
                              "CSUSHPISA", "GS1", "GS5", "MORTGAGE15US", "BAA10YM", "MICH"]}
    cpi = F["CPIAUCNS"]
    wx = wu_xia()
    ffr = F["FEDFUNDS"].copy()  # Wu-Xia shadow rate when negative
    neg = ffr.index.intersection(wx[wx < 0].index)
    ffr.loc[neg] = wx.loc[neg]

    d = pd.DataFrame({
        "pce": 100 * np.log(F["PCEPI"]),
        "gdp": 100 * np.log(sp_gdp()),
        "ur": F["UNRATE"],
        "ffr": ffr,
        "ip": 100 * np.log(F["INDPRO"]),
        "oil": 100 * np.log(F["MCOILBRENTEU"] / cpi),
        "sp500": 100 * np.log(sp500() / cpi),
        "house": 100 * np.log(F["CSUSHPISA"] / cpi),
        "gs1": F["GS1"],
        "gs5": F["GS5"],
        "mort15": F["MORTGAGE15US"],
        "ebp": ebp(),
        "baa_spread": F["BAA10YM"],
        "mich": F["MICH"],
        "shock": bauer_swanson(),
    }).loc[START:END]
    d.index = d.index.astype(str)
    d.index.name = "month"
    (ROOT / "data").mkdir(exist_ok=True)
    d.to_csv(ROOT / "data" / "monthly.csv")


if __name__ == "__main__":
    main()

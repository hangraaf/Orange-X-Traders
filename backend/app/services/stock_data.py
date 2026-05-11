"""Korean stock market data service using yfinance and curated data."""

import logging
from datetime import datetime, timedelta

import yfinance as yf

logger = logging.getLogger(__name__)

# Major Korean stocks with KRX tickers
KOREAN_STOCKS: dict[str, dict] = {
    "005930.KS": {
        "name": "삼성전자",
        "name_en": "Samsung Electronics",
        "sector": "IT/반도체",
        "sector_en": "IT/Semiconductors",
        "category": "tech",
    },
    "000660.KS": {
        "name": "SK하이닉스",
        "name_en": "SK Hynix",
        "sector": "IT/반도체",
        "sector_en": "IT/Semiconductors",
        "category": "tech",
    },
    "035420.KS": {
        "name": "NAVER",
        "name_en": "NAVER",
        "sector": "IT/플랫폼",
        "sector_en": "IT/Platform",
        "category": "tech",
    },
    "035720.KS": {
        "name": "카카오",
        "name_en": "Kakao",
        "sector": "IT/플랫폼",
        "sector_en": "IT/Platform",
        "category": "tech",
    },
    "051910.KS": {
        "name": "LG화학",
        "name_en": "LG Chem",
        "sector": "에너지/화학",
        "sector_en": "Energy/Chemicals",
        "category": "energy",
    },
    "006400.KS": {
        "name": "삼성SDI",
        "name_en": "Samsung SDI",
        "sector": "에너지/배터리",
        "sector_en": "Energy/Battery",
        "category": "energy",
    },
    "005380.KS": {
        "name": "현대자동차",
        "name_en": "Hyundai Motor",
        "sector": "자동차",
        "sector_en": "Automotive",
        "category": "auto",
    },
    "000270.KS": {
        "name": "기아",
        "name_en": "Kia",
        "sector": "자동차",
        "sector_en": "Automotive",
        "category": "auto",
    },
    "207940.KS": {
        "name": "삼성바이오로직스",
        "name_en": "Samsung Biologics",
        "sector": "바이오",
        "sector_en": "Bio/Healthcare",
        "category": "bio",
    },
    "068270.KS": {
        "name": "셀트리온",
        "name_en": "Celltrion",
        "sector": "바이오",
        "sector_en": "Bio/Healthcare",
        "category": "bio",
    },
    "105560.KS": {
        "name": "KB금융",
        "name_en": "KB Financial Group",
        "sector": "금융",
        "sector_en": "Finance",
        "category": "finance",
    },
    "055550.KS": {
        "name": "신한지주",
        "name_en": "Shinhan Financial",
        "sector": "금융",
        "sector_en": "Finance",
        "category": "finance",
    },
    "028260.KS": {
        "name": "삼성물산",
        "name_en": "Samsung C&T",
        "sector": "제조/건설",
        "sector_en": "Manufacturing/Construction",
        "category": "manufacturing",
    },
    "009150.KS": {
        "name": "삼성전기",
        "name_en": "Samsung Electro-Mechanics",
        "sector": "IT/전자부품",
        "sector_en": "IT/Electronic Components",
        "category": "tech",
    },
    "003550.KS": {
        "name": "LG",
        "name_en": "LG Corp",
        "sector": "지주회사",
        "sector_en": "Holding Company",
        "category": "manufacturing",
    },
    "066570.KS": {
        "name": "LG전자",
        "name_en": "LG Electronics",
        "sector": "전자/가전",
        "sector_en": "Electronics/Appliances",
        "category": "consumer",
    },
    "034730.KS": {
        "name": "SK",
        "name_en": "SK Inc",
        "sector": "지주회사",
        "sector_en": "Holding Company",
        "category": "energy",
    },
    "017670.KS": {
        "name": "SK텔레콤",
        "name_en": "SK Telecom",
        "sector": "통신",
        "sector_en": "Telecom",
        "category": "tech",
    },
    "032830.KS": {
        "name": "삼성생명",
        "name_en": "Samsung Life Insurance",
        "sector": "금융/보험",
        "sector_en": "Finance/Insurance",
        "category": "finance",
    },
    "030200.KS": {
        "name": "KT",
        "name_en": "KT Corp",
        "sector": "통신",
        "sector_en": "Telecom",
        "category": "tech",
    },
    "018260.KS": {
        "name": "삼성에스디에스",
        "name_en": "Samsung SDS",
        "sector": "IT서비스",
        "sector_en": "IT Services",
        "category": "tech",
    },
    "086790.KS": {
        "name": "하나금융지주",
        "name_en": "Hana Financial Group",
        "sector": "금융",
        "sector_en": "Finance",
        "category": "finance",
    },
    "036570.KS": {
        "name": "엔씨소프트",
        "name_en": "NCSoft",
        "sector": "게임/엔터",
        "sector_en": "Gaming/Entertainment",
        "category": "entertainment",
    },
    "259960.KS": {
        "name": "크래프톤",
        "name_en": "Krafton",
        "sector": "게임/엔터",
        "sector_en": "Gaming/Entertainment",
        "category": "entertainment",
    },
    "352820.KS": {
        "name": "하이브",
        "name_en": "HYBE",
        "sector": "엔터테인먼트",
        "sector_en": "Entertainment",
        "category": "entertainment",
    },
    "003670.KS": {
        "name": "포스코퓨처엠",
        "name_en": "POSCO Future M",
        "sector": "소재/배터리",
        "sector_en": "Materials/Battery",
        "category": "energy",
    },
    "010130.KS": {
        "name": "고려아연",
        "name_en": "Korea Zinc",
        "sector": "소재/비철금속",
        "sector_en": "Materials/Non-ferrous Metals",
        "category": "manufacturing",
    },
    "012330.KS": {
        "name": "현대모비스",
        "name_en": "Hyundai Mobis",
        "sector": "자동차부품",
        "sector_en": "Auto Parts",
        "category": "auto",
    },
    "004020.KS": {
        "name": "현대제철",
        "name_en": "Hyundai Steel",
        "sector": "철강",
        "sector_en": "Steel",
        "category": "manufacturing",
    },
    "090430.KS": {
        "name": "아모레퍼시픽",
        "name_en": "Amorepacific",
        "sector": "소비재/화장품",
        "sector_en": "Consumer/Cosmetics",
        "category": "consumer",
    },
}


def fetch_stock_data(ticker: str) -> dict | None:
    """Fetch current stock data from yfinance."""
    try:
        stock = yf.Ticker(ticker)
        info = stock.info

        hist = stock.history(period="3mo")
        price_history = []
        if not hist.empty:
            for date, row in hist.iterrows():
                price_history.append({
                    "date": date.strftime("%Y-%m-%d"),
                    "close": round(float(row["Close"])),
                    "volume": int(row["Volume"]),
                })

        current_price = info.get("currentPrice") or info.get("regularMarketPrice", 0)
        previous_close = info.get("previousClose", current_price)
        change_pct = (
            ((current_price - previous_close) / previous_close * 100)
            if previous_close
            else 0
        )

        market_cap_raw = info.get("marketCap", 0)
        if market_cap_raw >= 1_000_000_000_000:
            market_cap = f"{market_cap_raw / 1_000_000_000_000:.1f}조원"
        elif market_cap_raw >= 100_000_000:
            market_cap = f"{market_cap_raw / 100_000_000:.0f}억원"
        else:
            market_cap = f"{market_cap_raw:,}원"

        return {
            "current_price": int(current_price) if current_price else 0,
            "change_percent": round(change_pct, 2),
            "market_cap": market_cap,
            "per": round(info.get("trailingPE", 0) or 0, 2) or None,
            "pbr": round(info.get("priceToBook", 0) or 0, 2) or None,
            "roe": round(info.get("returnOnEquity", 0) * 100, 2) if info.get("returnOnEquity") else None,
            "operating_margin": round(info.get("operatingMargins", 0) * 100, 2) if info.get("operatingMargins") else None,
            "debt_ratio": round(info.get("debtToEquity", 0) or 0, 2) or None,
            "dividend_yield": round(info.get("dividendYield", 0) * 100, 2) if info.get("dividendYield") else None,
            "price_history": price_history,
            "52w_high": info.get("fiftyTwoWeekHigh"),
            "52w_low": info.get("fiftyTwoWeekLow"),
            "avg_volume": info.get("averageVolume"),
            "beta": info.get("beta"),
            "ev_ebitda": info.get("enterpriseToEbitda"),
        }
    except Exception as e:
        logger.warning("Failed to fetch data for %s: %s", ticker, e)
        return None


def fetch_all_stocks() -> list[dict]:
    """Fetch data for all tracked Korean stocks."""
    results = []
    for ticker, meta in KOREAN_STOCKS.items():
        data = fetch_stock_data(ticker)
        if data:
            results.append({
                "ticker": ticker,
                **meta,
                **data,
            })
    return results


def get_market_overview() -> dict:
    """Get KOSPI and KOSDAQ index overview."""
    kospi_data = {"index": "KOSPI", "value": 0, "change": 0, "change_percent": 0}
    kosdaq_data = {"index": "KOSDAQ", "value": 0, "change": 0, "change_percent": 0}

    try:
        kospi = yf.Ticker("^KS11")
        kospi_info = kospi.info
        kospi_data["value"] = round(kospi_info.get("regularMarketPrice", 0), 2)
        prev = kospi_info.get("previousClose", 0)
        if prev:
            kospi_data["change"] = round(kospi_data["value"] - prev, 2)
            kospi_data["change_percent"] = round(
                (kospi_data["change"] / prev) * 100, 2
            )
    except Exception as e:
        logger.warning("Failed to fetch KOSPI: %s", e)

    try:
        kosdaq = yf.Ticker("^KQ11")
        kosdaq_info = kosdaq.info
        kosdaq_data["value"] = round(kosdaq_info.get("regularMarketPrice", 0), 2)
        prev = kosdaq_info.get("previousClose", 0)
        if prev:
            kosdaq_data["change"] = round(kosdaq_data["value"] - prev, 2)
            kosdaq_data["change_percent"] = round(
                (kosdaq_data["change"] / prev) * 100, 2
            )
    except Exception as e:
        logger.warning("Failed to fetch KOSDAQ: %s", e)

    return {"kospi": kospi_data, "kosdaq": kosdaq_data}

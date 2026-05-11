"""Stock data and market overview router."""

from fastapi import APIRouter

from app.services.news_service import get_market_news
from app.services.stock_data import fetch_stock_data, get_market_overview, KOREAN_STOCKS

router = APIRouter(prefix="/api", tags=["stocks"])


@router.get("/market")
async def market_overview():
    """Get KOSPI and KOSDAQ market overview."""
    overview = get_market_overview()
    return overview


@router.get("/stock/{ticker}")
async def get_stock(ticker: str):
    """Get detailed data for a specific stock."""
    data = fetch_stock_data(ticker)
    if not data:
        return {"error": "Stock data not available"}
    meta = KOREAN_STOCKS.get(ticker, {})
    return {**meta, **data, "ticker": ticker}


@router.get("/news")
async def market_news(lang: str = "ko"):
    """Get market news."""
    return get_market_news(lang)

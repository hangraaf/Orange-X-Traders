"""News service for market-related news."""

import logging
from datetime import datetime

import httpx

logger = logging.getLogger(__name__)

# Simulated news data for demo (in production, integrate with news APIs)
SAMPLE_NEWS_KO = [
    {
        "title": "반도체 업황 회복 신호…AI 수요 확대 지속",
        "summary": "글로벌 AI 인프라 투자 확대로 메모리 반도체 수요가 지속 증가하고 있습니다.",
        "category": "tech",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "2차전지 소재주 실적 개선 기대",
        "summary": "전기차 판매 증가와 함께 배터리 소재 기업들의 실적 개선이 예상됩니다.",
        "category": "energy",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "바이오 신약 임상 성과 잇따라",
        "summary": "국내 바이오 기업들의 글로벌 임상시험 성과가 잇따르며 투자심리가 개선되고 있습니다.",
        "category": "bio",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "금리 인하 기대감에 금융주 강세",
        "summary": "한국은행의 기준금리 인하 기대감이 높아지며 금융주가 강세를 보이고 있습니다.",
        "category": "finance",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "K-콘텐츠 글로벌 흥행 지속",
        "summary": "K-드라마와 K-팝의 글로벌 인기가 지속되며 엔터테인먼트 기업 매출이 증가하고 있습니다.",
        "category": "entertainment",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "원/달러 환율 변동성 확대",
        "summary": "미 연준 통화정책 불확실성으로 원/달러 환율 변동성이 확대되고 있습니다.",
        "category": "macro",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "neutral",
    },
    {
        "title": "현대차그룹, 전기차 라인업 확대 가속",
        "summary": "현대자동차와 기아가 전기차 신모델 출시를 앞당기며 시장 점유율 확대를 노리고 있습니다.",
        "category": "auto",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "소비재 기업 실적 회복세",
        "summary": "내수 경기 회복과 함께 소비재 기업들의 매출이 점진적으로 개선되고 있습니다.",
        "category": "consumer",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
]

SAMPLE_NEWS_EN = [
    {
        "title": "Semiconductor Recovery Signals – AI Demand Continues to Expand",
        "summary": "Memory semiconductor demand continues to grow with global AI infrastructure investment expansion.",
        "category": "tech",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "Battery Material Stocks Expected to Improve",
        "summary": "Battery material companies are expected to see improved earnings with increasing EV sales.",
        "category": "energy",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "Bio Pharma Clinical Trial Successes Continue",
        "summary": "Korean bio companies continue to show positive global clinical trial results.",
        "category": "bio",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "Financial Stocks Rise on Rate Cut Expectations",
        "summary": "Financial stocks strengthen as expectations for Bank of Korea rate cuts increase.",
        "category": "finance",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "K-Content Global Success Continues",
        "summary": "K-drama and K-pop global popularity drives entertainment company revenue growth.",
        "category": "entertainment",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "KRW/USD Exchange Rate Volatility Increases",
        "summary": "Won-dollar exchange rate volatility expands amid Fed monetary policy uncertainty.",
        "category": "macro",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "neutral",
    },
    {
        "title": "Hyundai Motor Group Accelerates EV Lineup Expansion",
        "summary": "Hyundai and Kia advance new EV model launches to expand market share.",
        "category": "auto",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
    {
        "title": "Consumer Goods Companies Show Earnings Recovery",
        "summary": "Consumer goods companies see gradual revenue improvement with domestic economic recovery.",
        "category": "consumer",
        "date": datetime.now().strftime("%Y-%m-%d"),
        "sentiment": "positive",
    },
]


def get_market_news(language: str = "ko") -> list[dict]:
    """Return market news for the given language."""
    return SAMPLE_NEWS_KO if language == "ko" else SAMPLE_NEWS_EN

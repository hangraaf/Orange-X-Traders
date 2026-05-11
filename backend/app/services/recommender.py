"""Stock recommendation engine based on the 10 Commandments of stock analysis."""

import logging
from datetime import datetime

from app.models import AnalysisResponse, StockScore, UserAnswers

logger = logging.getLogger(__name__)


def _score_business_model(stock: dict, answers: UserAnswers) -> float:
    """1. 비즈니스 모델 평가"""
    score = 50.0
    if stock.get("market_cap") and "조" in stock["market_cap"]:
        score += 20
    category = stock.get("category", "")
    if category in answers.interest_sectors:
        score += 20
    if stock.get("operating_margin") and stock["operating_margin"] > 10:
        score += 10
    return min(score, 100)


def _score_financials(stock: dict) -> float:
    """2. 재무 상태 평가"""
    score = 50.0
    debt = stock.get("debt_ratio")
    if debt is not None:
        if debt < 50:
            score += 25
        elif debt < 100:
            score += 15
        elif debt < 200:
            score += 5
        else:
            score -= 10

    if stock.get("operating_margin") and stock["operating_margin"] > 0:
        score += 15
    if stock.get("current_price") and stock["current_price"] > 0:
        score += 10
    return min(max(score, 0), 100)


def _score_profitability(stock: dict) -> float:
    """3. 수익성 지표 평가"""
    score = 40.0
    roe = stock.get("roe")
    if roe is not None:
        if roe > 15:
            score += 30
        elif roe > 10:
            score += 20
        elif roe > 5:
            score += 10

    margin = stock.get("operating_margin")
    if margin is not None:
        if margin > 20:
            score += 20
        elif margin > 10:
            score += 15
        elif margin > 5:
            score += 10
    return min(score, 100)


def _score_industry(stock: dict, answers: UserAnswers) -> float:
    """4. 산업 환경과 경쟁 구조"""
    score = 50.0
    growth_sectors = {"tech", "bio", "energy", "auto"}
    if stock.get("category") in growth_sectors:
        score += 20
    if stock.get("category") in answers.interest_sectors:
        score += 15
    if stock.get("market_cap") and "조" in stock["market_cap"]:
        score += 15
    return min(score, 100)


def _score_valuation(stock: dict, answers: UserAnswers) -> float:
    """5. 밸류에이션 평가"""
    score = 50.0
    per = stock.get("per")
    if per is not None and per > 0:
        if per < 10:
            score += 25
        elif per < 15:
            score += 20
        elif per < 25:
            score += 10
        elif per > 50:
            score -= 10

    pbr = stock.get("pbr")
    if pbr is not None and pbr > 0:
        if pbr < 1:
            score += 15
        elif pbr < 2:
            score += 10
        elif pbr > 5:
            score -= 5

    if answers.investment_style == "conservative" and per and per > 30:
        score -= 15

    return min(max(score, 0), 100)


def _score_governance(stock: dict) -> float:
    """6. 경영진과 지배구조"""
    score = 60.0
    if stock.get("market_cap") and "조" in stock["market_cap"]:
        score += 20
    if stock.get("dividend_yield") and stock["dividend_yield"] > 0:
        score += 10
    if stock.get("roe") and stock["roe"] > 10:
        score += 10
    return min(score, 100)


def _score_cashflow(stock: dict) -> float:
    """7. 현금흐름과 배당 안정성"""
    score = 50.0
    div = stock.get("dividend_yield")
    if div is not None:
        if div > 3:
            score += 25
        elif div > 1.5:
            score += 15
        elif div > 0:
            score += 10

    if stock.get("operating_margin") and stock["operating_margin"] > 10:
        score += 15
    if stock.get("debt_ratio") and stock["debt_ratio"] < 100:
        score += 10
    return min(score, 100)


def _score_growth(stock: dict) -> float:
    """8. 성장 동력과 투자 계획"""
    score = 50.0
    growth_categories = {"tech", "bio", "energy", "auto"}
    if stock.get("category") in growth_categories:
        score += 25
    if stock.get("beta") and stock["beta"] > 1:
        score += 10
    if stock.get("operating_margin") and stock["operating_margin"] > 15:
        score += 15
    return min(score, 100)


def _score_valuation_trend(stock: dict) -> float:
    """9. 밸류에이션 트렌드"""
    score = 50.0
    history = stock.get("price_history", [])
    if len(history) >= 20:
        recent = [p["close"] for p in history[-10:]]
        older = [p["close"] for p in history[-20:-10]]
        if recent and older:
            recent_avg = sum(recent) / len(recent)
            older_avg = sum(older) / len(older)
            change = (recent_avg - older_avg) / older_avg * 100 if older_avg else 0
            if 0 < change < 10:
                score += 25
            elif 10 <= change < 20:
                score += 15
            elif change > 30:
                score -= 10
            elif change < -10:
                score += 10

    high = stock.get("52w_high")
    low = stock.get("52w_low")
    price = stock.get("current_price", 0)
    if high and low and price:
        position = (price - low) / (high - low) if (high - low) else 0.5
        if 0.3 < position < 0.7:
            score += 15
        elif position < 0.3:
            score += 20
    return min(max(score, 0), 100)


def _score_risk_momentum(stock: dict, answers: UserAnswers) -> float:
    """10. 리스크 요인과 모멘텀"""
    score = 50.0
    change = stock.get("change_percent", 0)
    if -2 < change < 5:
        score += 15
    elif change >= 5:
        score += 5

    beta = stock.get("beta")
    if beta is not None:
        if answers.risk_tolerance in ("5", "10") and beta > 1.5:
            score -= 15
        elif answers.risk_tolerance in ("20", "30") and beta > 1:
            score += 10
        if beta < 0.8:
            score += 10

    debt = stock.get("debt_ratio")
    if debt and debt > 200:
        score -= 15

    return min(max(score, 0), 100)


def _generate_reason(stock: dict, scores: dict[str, float]) -> tuple[str, str]:
    """Generate recommendation reasons in Korean and English."""
    reasons_ko = []
    reasons_en = []

    top_areas = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]

    area_names_ko = {
        "business_model": "비즈니스 모델",
        "financials": "재무 건전성",
        "profitability": "수익성",
        "industry": "산업 전망",
        "valuation": "밸류에이션",
        "governance": "지배구조",
        "cashflow": "현금흐름",
        "growth": "성장 동력",
        "valuation_trend": "밸류에이션 트렌드",
        "risk_momentum": "리스크/모멘텀",
    }
    area_names_en = {
        "business_model": "Business Model",
        "financials": "Financial Health",
        "profitability": "Profitability",
        "industry": "Industry Outlook",
        "valuation": "Valuation",
        "governance": "Governance",
        "cashflow": "Cash Flow",
        "growth": "Growth Drivers",
        "valuation_trend": "Valuation Trend",
        "risk_momentum": "Risk/Momentum",
    }

    for area, s in top_areas:
        if s >= 70:
            reasons_ko.append(f"{area_names_ko.get(area, area)}이(가) 우수합니다")
            reasons_en.append(f"Strong {area_names_en.get(area, area)}")

    if stock.get("per") and stock["per"] < 15:
        reasons_ko.append(f"PER {stock['per']}배로 저평가 구간")
        reasons_en.append(f"Undervalued with PER of {stock['per']}x")

    if stock.get("roe") and stock["roe"] > 15:
        reasons_ko.append(f"ROE {stock['roe']}%로 높은 자본효율성")
        reasons_en.append(f"High capital efficiency with ROE of {stock['roe']}%")

    if stock.get("dividend_yield") and stock["dividend_yield"] > 2:
        reasons_ko.append(f"배당수익률 {stock['dividend_yield']}%")
        reasons_en.append(f"Dividend yield of {stock['dividend_yield']}%")

    if not reasons_ko:
        reasons_ko.append("종합 분석 결과 투자 매력이 있습니다")
        reasons_en.append("Attractive based on comprehensive analysis")

    return ". ".join(reasons_ko) + ".", ". ".join(reasons_en) + "."


def _generate_risks(stock: dict) -> tuple[list[str], list[str]]:
    """Generate risk factors."""
    risks_ko = []
    risks_en = []

    if stock.get("per") and stock["per"] > 30:
        risks_ko.append("높은 PER로 고평가 우려")
        risks_en.append("High PER suggests potential overvaluation")
    if stock.get("debt_ratio") and stock["debt_ratio"] > 150:
        risks_ko.append("부채비율이 높아 재무 리스크 존재")
        risks_en.append("High debt ratio presents financial risk")
    if stock.get("beta") and stock["beta"] > 1.5:
        risks_ko.append("시장 변동성 대비 높은 베타")
        risks_en.append("High beta relative to market volatility")
    if stock.get("change_percent") and stock["change_percent"] < -3:
        risks_ko.append("최근 하락세 지속")
        risks_en.append("Recent downward trend")

    if not risks_ko:
        risks_ko.append("일반적 시장 리스크")
        risks_en.append("General market risk")

    return risks_ko, risks_en


def _generate_catalysts(stock: dict) -> tuple[list[str], list[str]]:
    """Generate growth catalysts."""
    catalysts_ko = []
    catalysts_en = []

    category = stock.get("category", "")
    catalyst_map = {
        "tech": ("AI/반도체 수요 확대", "AI/Semiconductor demand expansion"),
        "bio": ("신약 파이프라인 및 글로벌 진출", "Drug pipeline and global expansion"),
        "energy": ("친환경 에너지 전환 수혜", "Green energy transition benefits"),
        "auto": ("전기차 및 자율주행 성장", "EV and autonomous driving growth"),
        "finance": ("금리 환경 및 디지털 전환", "Interest rate environment and digital transformation"),
        "entertainment": ("글로벌 K-콘텐츠 확대", "Global K-content expansion"),
        "consumer": ("소비 회복 및 해외 시장 진출", "Consumer recovery and overseas expansion"),
        "manufacturing": ("인프라 투자 확대", "Infrastructure investment expansion"),
    }

    if category in catalyst_map:
        ko, en = catalyst_map[category]
        catalysts_ko.append(ko)
        catalysts_en.append(en)

    if stock.get("roe") and stock["roe"] > 10:
        catalysts_ko.append("높은 자본효율성 기반 성장 잠재력")
        catalysts_en.append("Growth potential based on high capital efficiency")

    if stock.get("dividend_yield") and stock["dividend_yield"] > 2:
        catalysts_ko.append("안정적 배당 수익")
        catalysts_en.append("Stable dividend income")

    if not catalysts_ko:
        catalysts_ko.append("시장 성장에 따른 수혜 기대")
        catalysts_en.append("Expected to benefit from market growth")

    return catalysts_ko, catalysts_en


def analyze_and_recommend(
    answers: UserAnswers, stocks_data: list[dict]
) -> AnalysisResponse:
    """Run the 10 Commandments analysis and return top 10 recommendations."""
    scored: list[StockScore] = []

    style_weights = {
        "conservative": {
            "financials": 1.3, "cashflow": 1.3, "valuation": 1.2,
            "risk_momentum": 1.2, "growth": 0.8,
        },
        "balanced": {},
        "aggressive": {
            "growth": 1.3, "industry": 1.2, "valuation_trend": 1.1,
            "financials": 0.9, "cashflow": 0.9,
        },
    }
    weights = style_weights.get(answers.investment_style, {})

    for stock in stocks_data:
        scores = {
            "business_model": _score_business_model(stock, answers),
            "financials": _score_financials(stock),
            "profitability": _score_profitability(stock),
            "industry": _score_industry(stock, answers),
            "valuation": _score_valuation(stock, answers),
            "governance": _score_governance(stock),
            "cashflow": _score_cashflow(stock),
            "growth": _score_growth(stock),
            "valuation_trend": _score_valuation_trend(stock),
            "risk_momentum": _score_risk_momentum(stock, answers),
        }

        for key in scores:
            scores[key] *= weights.get(key, 1.0)
            scores[key] = min(scores[key], 100)

        total = sum(scores.values()) / len(scores)

        reason_ko, reason_en = _generate_reason(stock, scores)
        risks_ko, risks_en = _generate_risks(stock)
        catalysts_ko, catalysts_en = _generate_catalysts(stock)

        scored.append(
            StockScore(
                ticker=stock["ticker"],
                name=stock["name"],
                name_en=stock["name_en"],
                sector=stock["sector"],
                sector_en=stock["sector_en"],
                current_price=stock.get("current_price", 0),
                change_percent=stock.get("change_percent", 0),
                market_cap=stock.get("market_cap", "N/A"),
                per=stock.get("per"),
                pbr=stock.get("pbr"),
                roe=stock.get("roe"),
                operating_margin=stock.get("operating_margin"),
                debt_ratio=stock.get("debt_ratio"),
                dividend_yield=stock.get("dividend_yield"),
                score=round(total, 1),
                score_breakdown={k: round(v, 1) for k, v in scores.items()},
                recommendation_reason=reason_ko,
                recommendation_reason_en=reason_en,
                risk_factors=risks_ko,
                risk_factors_en=risks_en,
                growth_catalysts=catalysts_ko,
                growth_catalysts_en=catalysts_en,
                price_history=stock.get("price_history", []),
            )
        )

    scored.sort(key=lambda x: x.score, reverse=True)
    top_10 = scored[:10]

    now = datetime.now()

    return AnalysisResponse(
        recommendations=top_10,
        market_summary=(
            f"{now.strftime('%Y년 %m월 %d일')} 기준 분석 결과입니다. "
            f"회원님의 투자 성향({answers.investment_style})과 "
            f"관심 섹터를 반영하여 10가지 투자 계명에 따라 "
            f"향후 3개월 내 유망한 종목을 선별했습니다."
        ),
        market_summary_en=(
            f"Analysis results as of {now.strftime('%B %d, %Y')}. "
            f"Based on your investment style ({answers.investment_style}) "
            f"and sectors of interest, we selected promising stocks "
            f"for the next 3 months using our 10 Commandments framework."
        ),
        analysis_date=now.strftime("%Y-%m-%d"),
        disclaimer=(
            "본 추천은 참고용이며, 투자 판단의 최종 책임은 투자자 본인에게 있습니다. "
            "과거 실적이 미래 수익을 보장하지 않습니다."
        ),
        disclaimer_en=(
            "These recommendations are for reference only. "
            "Final investment decisions are the investor's responsibility. "
            "Past performance does not guarantee future returns."
        ),
    )

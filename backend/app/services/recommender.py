"""Orangic X — Advanced stock recommendation engine.

A sophisticated analysis engine built on the 10 Commandments of stock analysis,
with strong sector affinity, multi-dimensional scoring, investment-profile-aware
weighting, and data-driven recommendation generation.
"""

import logging
import statistics
from datetime import datetime

from app.models import AnalysisResponse, StockScore, UserAnswers

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Sector affinity — the single biggest fix.  User-selected sectors must
# dominate the results.  We guarantee at least 60 % of the top-10 come from
# the user's chosen sectors (when enough stocks exist).
# ---------------------------------------------------------------------------

SECTOR_AFFINITY_BONUS = 18.0        # flat bonus added to total score
NON_SECTOR_PENALTY_FACTOR = 0.82    # multiplier applied to non-sector stocks
MIN_SECTOR_RATIO = 0.6              # at least 60 % of top-10 from user sectors


# ---------------------------------------------------------------------------
# Helper: safe numeric access
# ---------------------------------------------------------------------------

def _n(stock: dict, key: str, default: float = 0.0) -> float:
    v = stock.get(key)
    if v is None:
        return default
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _price_history_closes(stock: dict) -> list[float]:
    return [p["close"] for p in stock.get("price_history", []) if "close" in p]


# ---------------------------------------------------------------------------
# 1. 비즈니스 모델 — Business Model Quality
# ---------------------------------------------------------------------------

def _score_business_model(stock: dict, answers: UserAnswers) -> float:
    """Evaluate sustainable competitive advantages and business quality."""
    score = 30.0

    # Market cap tier — larger = more proven model
    mc = stock.get("market_cap", "")
    if "조" in mc:
        try:
            cap_val = float(mc.replace("조원", "").replace("조", ""))
            if cap_val >= 50:
                score += 25
            elif cap_val >= 10:
                score += 20
            else:
                score += 15
        except ValueError:
            score += 15
    elif "억" in mc:
        score += 5

    # Operating margin reflects pricing power / moat
    margin = _n(stock, "operating_margin")
    if margin > 25:
        score += 20
    elif margin > 15:
        score += 15
    elif margin > 8:
        score += 10
    elif margin > 0:
        score += 5

    # ROE shows capital efficiency of the business model
    roe = _n(stock, "roe")
    if roe > 20:
        score += 15
    elif roe > 12:
        score += 10
    elif roe > 5:
        score += 5

    # Revenue stability proxy — low price volatility = stable business
    closes = _price_history_closes(stock)
    if len(closes) >= 20:
        cv = statistics.stdev(closes) / statistics.mean(closes) if statistics.mean(closes) else 1
        if cv < 0.05:
            score += 10
        elif cv < 0.10:
            score += 7
        elif cv < 0.15:
            score += 3

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 2. 재무 상태 — Financial Health
# ---------------------------------------------------------------------------

def _score_financials(stock: dict) -> float:
    """Evaluate balance sheet strength and financial stability."""
    score = 25.0

    # Debt-to-equity ratio (lower = healthier)
    debt = _n(stock, "debt_ratio")
    if debt > 0:
        if debt < 30:
            score += 30
        elif debt < 60:
            score += 25
        elif debt < 100:
            score += 15
        elif debt < 150:
            score += 5
        elif debt < 250:
            score -= 5
        else:
            score -= 15

    # Operating margin — ability to generate profit
    margin = _n(stock, "operating_margin")
    if margin > 20:
        score += 20
    elif margin > 10:
        score += 15
    elif margin > 5:
        score += 10
    elif margin > 0:
        score += 5
    else:
        score -= 5

    # Dividend as sign of financial health
    div = _n(stock, "dividend_yield")
    if div > 3:
        score += 15
    elif div > 1:
        score += 10
    elif div > 0:
        score += 5

    # EV/EBITDA — enterprise value efficiency
    ev = _n(stock, "ev_ebitda")
    if ev > 0:
        if ev < 8:
            score += 10
        elif ev < 15:
            score += 5
        elif ev > 30:
            score -= 5

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 3. 수익성 — Profitability
# ---------------------------------------------------------------------------

def _score_profitability(stock: dict) -> float:
    """Evaluate earnings quality and margin structure."""
    score = 20.0

    roe = _n(stock, "roe")
    if roe > 25:
        score += 30
    elif roe > 18:
        score += 25
    elif roe > 12:
        score += 18
    elif roe > 8:
        score += 12
    elif roe > 3:
        score += 5
    elif roe < 0:
        score -= 10

    margin = _n(stock, "operating_margin")
    if margin > 30:
        score += 25
    elif margin > 20:
        score += 20
    elif margin > 12:
        score += 15
    elif margin > 5:
        score += 8
    elif margin <= 0:
        score -= 5

    # PBR as proxy for return on assets
    pbr = _n(stock, "pbr")
    if pbr > 0:
        if 1.0 < pbr < 3.0:
            score += 10
        elif pbr <= 1.0:
            score += 5
        elif pbr > 8:
            score -= 5

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 4. 산업 환경 — Industry & Competitive Position
# ---------------------------------------------------------------------------

# Sector-specific growth outlook scores (based on macro trends)
SECTOR_GROWTH_OUTLOOK: dict[str, float] = {
    "tech": 22,
    "bio": 20,
    "energy": 18,
    "auto": 18,
    "finance": 12,
    "entertainment": 14,
    "consumer": 10,
    "manufacturing": 8,
}


def _score_industry(stock: dict, answers: UserAnswers,
                    all_stocks: list[dict]) -> float:
    """Evaluate industry attractiveness and competitive position."""
    score = 25.0
    category = stock.get("category", "")

    # Industry growth outlook
    score += SECTOR_GROWTH_OUTLOOK.get(category, 5)

    # Competitive position — market cap rank within same sector
    peers = [s for s in all_stocks if s.get("category") == category]
    if peers:
        peer_caps = []
        for p in peers:
            mc = p.get("market_cap", "")
            if "조" in mc:
                try:
                    peer_caps.append((p["ticker"], float(mc.replace("조원", "").replace("조", ""))))
                except ValueError:
                    peer_caps.append((p["ticker"], 0))
            else:
                peer_caps.append((p["ticker"], 0))
        peer_caps.sort(key=lambda x: x[1], reverse=True)
        rank = next((i for i, (t, _) in enumerate(peer_caps) if t == stock["ticker"]), len(peer_caps))
        if rank == 0:
            score += 20  # sector leader
        elif rank == 1:
            score += 12
        else:
            score += 5

    # Sector momentum — average recent performance of sector peers
    peer_changes = [_n(p, "change_percent") for p in peers if _n(p, "change_percent") != 0]
    if peer_changes:
        sector_momentum = sum(peer_changes) / len(peer_changes)
        if sector_momentum > 3:
            score += 10
        elif sector_momentum > 0:
            score += 5
        elif sector_momentum < -3:
            score -= 5

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 5. 밸류에이션 — Valuation
# ---------------------------------------------------------------------------

def _score_valuation(stock: dict, answers: UserAnswers,
                     all_stocks: list[dict]) -> float:
    """Evaluate whether the stock price is attractive relative to fundamentals."""
    score = 30.0
    category = stock.get("category", "")

    # PER scoring — relative to sector average
    per = _n(stock, "per")
    sector_pers = [_n(s, "per") for s in all_stocks
                   if s.get("category") == category and _n(s, "per") > 0]
    if per > 0 and sector_pers:
        sector_avg_per = sum(sector_pers) / len(sector_pers)
        ratio = per / sector_avg_per if sector_avg_per else 1
        if ratio < 0.6:
            score += 25  # deeply undervalued vs peers
        elif ratio < 0.85:
            score += 18
        elif ratio < 1.1:
            score += 10  # fair value
        elif ratio > 1.5:
            score -= 10  # overvalued vs peers
    elif per > 0:
        if per < 10:
            score += 22
        elif per < 15:
            score += 15
        elif per < 25:
            score += 8
        elif per > 50:
            score -= 10

    # PBR scoring
    pbr = _n(stock, "pbr")
    if pbr > 0:
        if pbr < 0.7:
            score += 18
        elif pbr < 1.0:
            score += 14
        elif pbr < 1.5:
            score += 8
        elif pbr < 3:
            score += 3
        elif pbr > 5:
            score -= 8

    # EV/EBITDA
    ev = _n(stock, "ev_ebitda")
    if ev > 0:
        if ev < 6:
            score += 12
        elif ev < 10:
            score += 8
        elif ev < 15:
            score += 3
        elif ev > 25:
            score -= 5

    # Conservative investors penalized for expensive stocks
    if answers.investment_style == "conservative":
        if per > 30:
            score -= 12
        if pbr > 3:
            score -= 8

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 6. 지배구조 — Governance & Management
# ---------------------------------------------------------------------------

def _score_governance(stock: dict) -> float:
    """Evaluate corporate governance quality (proxy-based)."""
    score = 40.0

    # Large-cap = better institutional oversight / governance standards
    mc = stock.get("market_cap", "")
    if "조" in mc:
        try:
            cap_val = float(mc.replace("조원", "").replace("조", ""))
            if cap_val >= 30:
                score += 20
            elif cap_val >= 10:
                score += 15
            else:
                score += 10
        except ValueError:
            score += 10
    elif "억" in mc:
        score += 3

    # Consistent dividend = shareholder-friendly
    div = _n(stock, "dividend_yield")
    if div > 3:
        score += 20
    elif div > 1.5:
        score += 15
    elif div > 0:
        score += 8

    # High ROE with reasonable debt = effective management
    roe = _n(stock, "roe")
    debt = _n(stock, "debt_ratio")
    if roe > 12 and debt < 100:
        score += 15
    elif roe > 8:
        score += 8

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 7. 현금흐름 — Cash Flow & Dividend Stability
# ---------------------------------------------------------------------------

def _score_cashflow(stock: dict, answers: UserAnswers) -> float:
    """Evaluate cash generation ability and dividend safety."""
    score = 25.0

    # Operating margin as proxy for operating cash flow
    margin = _n(stock, "operating_margin")
    if margin > 25:
        score += 25
    elif margin > 15:
        score += 20
    elif margin > 8:
        score += 12
    elif margin > 0:
        score += 5
    else:
        score -= 10

    # Dividend yield & consistency
    div = _n(stock, "dividend_yield")
    if div > 4:
        score += 22
    elif div > 2.5:
        score += 18
    elif div > 1:
        score += 12
    elif div > 0:
        score += 5

    # Low debt = better cash flow coverage
    debt = _n(stock, "debt_ratio")
    if debt > 0:
        if debt < 50:
            score += 15
        elif debt < 100:
            score += 10
        elif debt < 150:
            score += 3
        else:
            score -= 5

    # Conservative/balanced investors value cash flow more
    if answers.investment_style == "conservative" and div > 2:
        score += 8

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 8. 성장 동력 — Growth Drivers
# ---------------------------------------------------------------------------

def _score_growth(stock: dict, answers: UserAnswers) -> float:
    """Evaluate future growth potential and catalysts."""
    score = 25.0
    category = stock.get("category", "")

    # Sector-inherent growth potential
    high_growth = {"tech": 25, "bio": 22, "energy": 18, "auto": 18}
    moderate_growth = {"entertainment": 14, "finance": 10, "consumer": 10, "manufacturing": 8}
    score += high_growth.get(category, moderate_growth.get(category, 5))

    # Beta > 1 = more growth-oriented
    beta = _n(stock, "beta")
    if beta > 1.3:
        score += 12
    elif beta > 1.0:
        score += 8
    elif beta > 0:
        score += 3

    # High margin = reinvestment capacity
    margin = _n(stock, "operating_margin")
    if margin > 20:
        score += 15
    elif margin > 10:
        score += 10
    elif margin > 5:
        score += 5

    # Recent positive momentum suggests catalysts are playing out
    change = _n(stock, "change_percent")
    if change > 5:
        score += 8
    elif change > 2:
        score += 5

    # Aggressive investors: boost growth score
    if answers.investment_style == "aggressive":
        score = score * 1.1

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 9. 밸류에이션 트렌드 — Valuation Trend Analysis
# ---------------------------------------------------------------------------

def _score_valuation_trend(stock: dict, answers: UserAnswers) -> float:
    """Analyze price trend, momentum quality, and 52-week positioning."""
    score = 30.0
    closes = _price_history_closes(stock)

    if len(closes) >= 30:
        # 3-period momentum analysis
        third = len(closes) // 3
        p1 = statistics.mean(closes[:third])
        p2 = statistics.mean(closes[third:2*third])
        p3 = statistics.mean(closes[2*third:])

        # Accelerating uptrend is best
        chg_early = (p2 - p1) / p1 * 100 if p1 else 0
        chg_late = (p3 - p2) / p2 * 100 if p2 else 0

        if chg_late > 0 and chg_early > 0:
            score += 20  # sustained uptrend
        elif chg_late > 0 and chg_early <= 0:
            score += 18  # reversal/recovery
        elif chg_late > -3 and chg_early > 0:
            score += 10  # mild consolidation after rise
        elif chg_late < -5:
            score -= 5   # downtrend

        # Trend stability — lower volatility in recent period = cleaner trend
        recent_closes = closes[-15:]
        if len(recent_closes) >= 5:
            cv = statistics.stdev(recent_closes) / statistics.mean(recent_closes) if statistics.mean(recent_closes) else 1
            if cv < 0.03:
                score += 10  # very stable
            elif cv < 0.06:
                score += 7
            elif cv < 0.10:
                score += 3

    elif len(closes) >= 10:
        recent = statistics.mean(closes[-5:])
        older = statistics.mean(closes[:5])
        chg = (recent - older) / older * 100 if older else 0
        if 0 < chg < 10:
            score += 15
        elif chg >= 10:
            score += 8
        elif chg < -5:
            score -= 5

    # 52-week position — bargain zone or momentum zone
    high = _n(stock, "52w_high")
    low = _n(stock, "52w_low")
    price = _n(stock, "current_price")
    if high > low > 0 and price > 0:
        position = (price - low) / (high - low)
        if answers.investment_style == "aggressive":
            # Aggressive: favor momentum (higher position OK)
            if 0.5 < position < 0.85:
                score += 12
            elif 0.3 < position <= 0.5:
                score += 8
        else:
            # Conservative/balanced: favor value (lower position)
            if position < 0.3:
                score += 15  # near 52-week low = potential value
            elif position < 0.5:
                score += 10
            elif position > 0.9:
                score -= 8  # near 52-week high = risky

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# 10. 리스크/모멘텀 — Risk & Momentum
# ---------------------------------------------------------------------------

def _score_risk_momentum(stock: dict, answers: UserAnswers) -> float:
    """Evaluate risk-adjusted momentum and downside protection."""
    score = 35.0

    # Price momentum
    change = _n(stock, "change_percent")
    if 0 < change <= 3:
        score += 15  # healthy gain
    elif 3 < change <= 8:
        score += 10  # strong but watch
    elif change > 8:
        score += 3   # possibly overextended
    elif -3 <= change < 0:
        score += 8   # minor dip — potential entry
    elif change < -5:
        score -= 5   # significant decline

    # Beta-adjusted risk per user profile
    beta = _n(stock, "beta")
    risk_tol = answers.risk_tolerance

    if beta > 0:
        if risk_tol in ("5", "10"):
            # Low risk tolerance
            if beta < 0.7:
                score += 18
            elif beta < 1.0:
                score += 10
            elif beta > 1.3:
                score -= 15
            elif beta > 1.0:
                score -= 5
        elif risk_tol == "20":
            if beta < 1.0:
                score += 12
            elif beta < 1.3:
                score += 5
            elif beta > 1.5:
                score -= 8
        else:  # 30 — high tolerance
            if beta > 1.0:
                score += 10
            if beta > 1.5:
                score += 5

    # Debt risk
    debt = _n(stock, "debt_ratio")
    if debt > 250:
        score -= 15
    elif debt > 150:
        score -= 8
    elif debt < 50:
        score += 8

    # Volume trend — higher avg volume = more liquid = less risk
    vol = _n(stock, "avg_volume")
    if vol > 5_000_000:
        score += 8
    elif vol > 1_000_000:
        score += 5

    # Price volatility risk
    closes = _price_history_closes(stock)
    if len(closes) >= 20:
        cv = statistics.stdev(closes) / statistics.mean(closes) if statistics.mean(closes) else 1
        if cv > 0.20:
            score -= 10  # very volatile
        elif cv > 0.12:
            score -= 3
        elif cv < 0.05:
            score += 8  # very stable

    return min(max(score, 0), 100)


# ---------------------------------------------------------------------------
# Recommendation reason generator — data-driven, bilingual
# ---------------------------------------------------------------------------

def _generate_reason(stock: dict, scores: dict[str, float],
                     answers: UserAnswers, sector_match: bool) -> tuple[str, str]:
    """Generate detailed, data-driven recommendation reasons."""
    reasons_ko: list[str] = []
    reasons_en: list[str] = []

    area_ko = {
        "business_model": "비즈니스 모델",
        "financials": "재무 건전성",
        "profitability": "수익성",
        "industry": "산업 전망",
        "valuation": "밸류에이션",
        "governance": "지배구조",
        "cashflow": "현금흐름",
        "growth": "성장 동력",
        "valuation_trend": "가격 추세",
        "risk_momentum": "리스크/모멘텀",
    }
    area_en = {
        "business_model": "Business Model",
        "financials": "Financial Health",
        "profitability": "Profitability",
        "industry": "Industry Outlook",
        "valuation": "Valuation",
        "governance": "Governance",
        "cashflow": "Cash Flow",
        "growth": "Growth Drivers",
        "valuation_trend": "Price Trend",
        "risk_momentum": "Risk/Momentum",
    }

    # Sector match reason
    if sector_match:
        cat = stock.get("category", "")
        sector_name = stock.get("sector", cat)
        sector_name_en = stock.get("sector_en", cat)
        reasons_ko.append(f"관심 섹터({sector_name})에 부합하는 종목")
        reasons_en.append(f"Matches your interest sector ({sector_name_en})")

    # Top 3 scoring areas
    top3 = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:3]
    for area_key, s in top3:
        if s >= 70:
            reasons_ko.append(f"{area_ko.get(area_key, area_key)} 우수 ({s:.0f}점)")
            reasons_en.append(f"Strong {area_en.get(area_key, area_key)} ({s:.0f}pts)")

    # Specific financial highlights
    per = _n(stock, "per")
    if 0 < per < 12:
        reasons_ko.append(f"PER {per:.1f}배로 저평가 매력")
        reasons_en.append(f"Attractively valued at PER {per:.1f}x")

    roe = _n(stock, "roe")
    if roe > 15:
        reasons_ko.append(f"ROE {roe:.1f}%로 우수한 자본효율")
        reasons_en.append(f"Excellent capital efficiency (ROE {roe:.1f}%)")

    margin = _n(stock, "operating_margin")
    if margin > 15:
        reasons_ko.append(f"영업이익률 {margin:.1f}%로 높은 수익 체력")
        reasons_en.append(f"Strong profitability (OP margin {margin:.1f}%)")

    div = _n(stock, "dividend_yield")
    if div > 2:
        reasons_ko.append(f"배당수익률 {div:.1f}%")
        reasons_en.append(f"Dividend yield {div:.1f}%")

    change = _n(stock, "change_percent")
    if change > 3:
        reasons_ko.append(f"최근 {change:.1f}% 상승 모멘텀")
        reasons_en.append(f"Recent +{change:.1f}% momentum")

    if not reasons_ko:
        reasons_ko.append("종합 분석 결과 투자 매력 보유")
        reasons_en.append("Attractive based on comprehensive analysis")

    return ". ".join(reasons_ko[:5]) + ".", ". ".join(reasons_en[:5]) + "."


# ---------------------------------------------------------------------------
# Risk factor generator
# ---------------------------------------------------------------------------

def _generate_risks(stock: dict, answers: UserAnswers) -> tuple[list[str], list[str]]:
    """Generate specific, quantified risk factors."""
    risks_ko: list[str] = []
    risks_en: list[str] = []

    per = _n(stock, "per")
    if per > 40:
        risks_ko.append(f"PER {per:.1f}배 — 고평가 부담 (업종 평균 대비 주의)")
        risks_en.append(f"PER {per:.1f}x — Overvaluation risk")
    elif per > 25:
        risks_ko.append(f"PER {per:.1f}배 — 밸류에이션 부담 가능성")
        risks_en.append(f"PER {per:.1f}x — Moderate valuation concern")

    debt = _n(stock, "debt_ratio")
    if debt > 200:
        risks_ko.append(f"부채비율 {debt:.0f}% — 재무 건전성 우려")
        risks_en.append(f"Debt ratio {debt:.0f}% — Financial health concern")
    elif debt > 120:
        risks_ko.append(f"부채비율 {debt:.0f}% — 다소 높은 레버리지")
        risks_en.append(f"Debt ratio {debt:.0f}% — Moderate leverage")

    beta = _n(stock, "beta")
    if beta > 1.5:
        risks_ko.append(f"베타 {beta:.2f} — 시장 대비 높은 변동성")
        risks_en.append(f"Beta {beta:.2f} — High volatility vs market")

    change = _n(stock, "change_percent")
    if change < -5:
        risks_ko.append(f"최근 {change:.1f}% 하락 — 단기 하락 모멘텀")
        risks_en.append(f"Recent {change:.1f}% decline — Short-term bearish")
    elif change > 10:
        risks_ko.append(f"최근 {change:.1f}% 급등 — 단기 조정 가능성")
        risks_en.append(f"Recent {change:.1f}% surge — Possible correction")

    # 52-week high proximity
    high = _n(stock, "52w_high")
    price = _n(stock, "current_price")
    if high > 0 and price > 0:
        pct_from_high = (high - price) / high * 100
        if pct_from_high < 5:
            risks_ko.append("52주 신고가 근접 — 차익 실현 매물 주의")
            risks_en.append("Near 52-week high — Watch for profit-taking")

    margin = _n(stock, "operating_margin")
    if margin < 3 and margin >= 0:
        risks_ko.append(f"영업이익률 {margin:.1f}% — 낮은 수익성")
        risks_en.append(f"OP margin {margin:.1f}% — Low profitability")
    elif margin < 0:
        risks_ko.append(f"영업이익률 {margin:.1f}% — 영업 적자")
        risks_en.append(f"OP margin {margin:.1f}% — Operating loss")

    if not risks_ko:
        risks_ko.append("일반적 시장 리스크 — 거시경제 및 환율 변동")
        risks_en.append("General market risk — Macro & FX volatility")

    return risks_ko[:5], risks_en[:5]


# ---------------------------------------------------------------------------
# Growth catalyst generator
# ---------------------------------------------------------------------------

CATALYST_MAP_KO: dict[str, list[str]] = {
    "tech": [
        "AI·반도체 슈퍼사이클 수혜",
        "글로벌 데이터센터 투자 확대",
        "온디바이스 AI 확산에 따른 수요 증가",
    ],
    "bio": [
        "신약 파이프라인 임상 진전",
        "글로벌 바이오시밀러 시장 확대",
        "고령화 사회 진입에 따른 헬스케어 수요 증가",
    ],
    "energy": [
        "2차전지·배터리 소재 수요 증가",
        "친환경 에너지 전환 정책 수혜",
        "글로벌 전기차 판매 확대",
    ],
    "auto": [
        "전기차 및 자율주행 기술 선도",
        "글로벌 시장 점유율 확대",
        "UAM·로보틱스 등 미래 모빌리티 진출",
    ],
    "finance": [
        "금리 사이클 전환에 따른 수익 개선",
        "디지털 금융 플랫폼 확대",
        "주주환원 정책 강화 기대",
    ],
    "entertainment": [
        "K-콘텐츠 글로벌 IP 가치 확대",
        "AI 기반 콘텐츠 제작 효율화",
        "글로벌 스트리밍 플랫폼 성장",
    ],
    "consumer": [
        "K-뷰티·K-소비재 글로벌 수출 확대",
        "내수 소비 회복 기대",
        "프리미엄 브랜드 전략 강화",
    ],
    "manufacturing": [
        "인프라 투자 확대 수혜",
        "스마트 팩토리 및 자동화 투자",
        "글로벌 공급망 재편에 따른 기회",
    ],
}

CATALYST_MAP_EN: dict[str, list[str]] = {
    "tech": [
        "AI & semiconductor super-cycle beneficiary",
        "Global data center investment expansion",
        "On-device AI proliferation driving demand",
    ],
    "bio": [
        "Drug pipeline clinical progress",
        "Global biosimilar market expansion",
        "Aging population driving healthcare demand",
    ],
    "energy": [
        "Secondary battery & materials demand growth",
        "Green energy transition policy benefits",
        "Global EV sales expansion",
    ],
    "auto": [
        "EV and autonomous driving technology leadership",
        "Global market share expansion",
        "Future mobility (UAM, robotics) initiatives",
    ],
    "finance": [
        "Interest rate cycle shift improving profitability",
        "Digital finance platform expansion",
        "Enhanced shareholder return policies",
    ],
    "entertainment": [
        "K-content global IP value growth",
        "AI-powered content production efficiency",
        "Global streaming platform expansion",
    ],
    "consumer": [
        "K-beauty & consumer goods global export growth",
        "Domestic consumption recovery",
        "Premium brand strategy strengthening",
    ],
    "manufacturing": [
        "Infrastructure investment beneficiary",
        "Smart factory & automation investment",
        "Global supply chain restructuring opportunities",
    ],
}


def _generate_catalysts(stock: dict) -> tuple[list[str], list[str]]:
    """Generate sector-specific growth catalysts."""
    category = stock.get("category", "")
    catalysts_ko = CATALYST_MAP_KO.get(category, ["시장 성장에 따른 수혜 기대"])[:2]
    catalysts_en = CATALYST_MAP_EN.get(category, ["Expected market growth benefits"])[:2]

    roe = _n(stock, "roe")
    if roe > 15:
        catalysts_ko.append("높은 자본효율 기반 재투자 여력 확보")
        catalysts_en.append("High ROE enables strong reinvestment capacity")

    div = _n(stock, "dividend_yield")
    if div > 2:
        catalysts_ko.append("안정적 배당 수익 + 자본이득 기대")
        catalysts_en.append("Stable dividends + potential capital appreciation")

    margin = _n(stock, "operating_margin")
    if margin > 20:
        catalysts_ko.append("높은 영업레버리지로 이익 증가 가속 가능")
        catalysts_en.append("High operating leverage can accelerate profit growth")

    return catalysts_ko[:4], catalysts_en[:4]


# ---------------------------------------------------------------------------
# Investment profile–aware weight system
# ---------------------------------------------------------------------------

STYLE_WEIGHTS: dict[str, dict[str, float]] = {
    "conservative": {
        "financials": 1.35, "cashflow": 1.30, "governance": 1.20,
        "valuation": 1.25, "risk_momentum": 1.20,
        "growth": 0.75, "valuation_trend": 0.85,
    },
    "balanced": {
        "valuation": 1.10, "profitability": 1.10, "financials": 1.05,
    },
    "aggressive": {
        "growth": 1.35, "industry": 1.25, "valuation_trend": 1.20,
        "risk_momentum": 1.10,
        "financials": 0.85, "cashflow": 0.80, "governance": 0.80,
    },
}

HORIZON_WEIGHTS: dict[str, dict[str, float]] = {
    "short": {
        "valuation_trend": 1.30, "risk_momentum": 1.25,
        "growth": 0.85, "governance": 0.80,
    },
    "medium": {
        "valuation": 1.10, "industry": 1.10,
    },
    "long": {
        "business_model": 1.25, "growth": 1.20, "financials": 1.15,
        "governance": 1.15,
        "valuation_trend": 0.80, "risk_momentum": 0.85,
    },
}

AMOUNT_WEIGHTS: dict[str, dict[str, float]] = {
    "xlarge": {"governance": 1.15, "cashflow": 1.10},
    "large": {"governance": 1.05},
}


# ---------------------------------------------------------------------------
# Main analysis entry point — the Orangic X engine
# ---------------------------------------------------------------------------

def analyze_and_recommend(
    answers: UserAnswers, stocks_data: list[dict]
) -> AnalysisResponse:
    """Run the Orangic X multi-dimensional analysis and return top 10."""

    scored: list[tuple[StockScore, bool]] = []  # (score_obj, is_sector_match)

    # Merge all weight dimensions
    combined_weights: dict[str, float] = {}
    for src in (
        STYLE_WEIGHTS.get(answers.investment_style, {}),
        HORIZON_WEIGHTS.get(answers.investment_horizon, {}),
        AMOUNT_WEIGHTS.get(answers.investment_amount, {}),
    ):
        for k, v in src.items():
            combined_weights[k] = combined_weights.get(k, 1.0) * v

    for stock in stocks_data:
        sector_match = stock.get("category", "") in answers.interest_sectors

        scores = {
            "business_model": _score_business_model(stock, answers),
            "financials": _score_financials(stock),
            "profitability": _score_profitability(stock),
            "industry": _score_industry(stock, answers, stocks_data),
            "valuation": _score_valuation(stock, answers, stocks_data),
            "governance": _score_governance(stock),
            "cashflow": _score_cashflow(stock, answers),
            "growth": _score_growth(stock, answers),
            "valuation_trend": _score_valuation_trend(stock, answers),
            "risk_momentum": _score_risk_momentum(stock, answers),
        }

        # Apply combined weights
        for key in scores:
            scores[key] *= combined_weights.get(key, 1.0)
            scores[key] = min(scores[key], 100)

        total = sum(scores.values()) / len(scores)

        # Sector affinity — the key differentiator
        if sector_match:
            total += SECTOR_AFFINITY_BONUS
        else:
            total *= NON_SECTOR_PENALTY_FACTOR

        total = min(max(total, 0), 100)

        reason_ko, reason_en = _generate_reason(stock, scores, answers, sector_match)
        risks_ko, risks_en = _generate_risks(stock, answers)
        catalysts_ko, catalysts_en = _generate_catalysts(stock)

        stock_score = StockScore(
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
        scored.append((stock_score, sector_match))

    # --- Sector-guaranteed ranking ---
    # Sort all by score
    scored.sort(key=lambda x: x[0].score, reverse=True)

    sector_stocks = [(s, m) for s, m in scored if m]
    other_stocks = [(s, m) for s, m in scored if not m]

    # Build final top-10 with sector guarantee
    min_sector_count = min(
        int(10 * MIN_SECTOR_RATIO),
        len(sector_stocks),
    )
    remaining_slots = 10 - min_sector_count

    top_10_items: list[StockScore] = []

    # Fill sector slots first
    for s, _ in sector_stocks[:min_sector_count]:
        top_10_items.append(s)

    # Remaining slots: merge remaining sector + non-sector, pick best
    leftover = (
        [(s, m) for s, m in sector_stocks[min_sector_count:]]
        + other_stocks
    )
    leftover.sort(key=lambda x: x[0].score, reverse=True)

    for s, _ in leftover:
        if len(top_10_items) >= 10:
            break
        if s not in top_10_items:
            top_10_items.append(s)

    # Final sort by score
    top_10_items.sort(key=lambda x: x.score, reverse=True)

    now = datetime.now()

    # Build detailed market summary
    sector_names = ", ".join(answers.interest_sectors)
    style_ko = {
        "conservative": "안정형",
        "balanced": "균형형",
        "aggressive": "공격형",
    }.get(answers.investment_style, answers.investment_style)

    return AnalysisResponse(
        recommendations=top_10_items,
        market_summary=(
            f"{now.strftime('%Y년 %m월 %d일')} 기준 Orangic X 분석 결과입니다. "
            f"회원님의 투자 성향({style_ko})과 관심 섹터를 반영하여 "
            f"10가지 투자 계명에 따라 향후 3개월 내 유망한 종목을 선별했습니다."
        ),
        market_summary_en=(
            f"Orangic X analysis results as of {now.strftime('%B %d, %Y')}. "
            f"Based on your investment style ({answers.investment_style}) "
            f"and sectors of interest, we selected promising stocks "
            f"for the next 3 months using our 10 Commandments framework."
        ),
        analysis_date=now.strftime("%Y-%m-%d"),
        disclaimer=(
            "본 추천은 Orangic X 엔진의 정량 분석에 기반한 참고 자료이며, "
            "투자 판단의 최종 책임은 투자자 본인에게 있습니다. "
            "과거 실적이 미래 수익을 보장하지 않습니다."
        ),
        disclaimer_en=(
            "These recommendations are based on Orangic X quantitative analysis "
            "and are for reference only. Final investment decisions are the "
            "investor's responsibility. Past performance does not guarantee "
            "future returns."
        ),
    )

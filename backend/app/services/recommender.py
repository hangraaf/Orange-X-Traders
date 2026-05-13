"""Orangic X — Advanced stock recommendation engine.

A sophisticated analysis engine built on the 10 Commandments of stock analysis,
with multi-dimensional scoring, investment-profile-aware weighting, and
data-driven recommendation generation.

Architecture (v2 — strict sector filtering):
  The analysis router pre-filters stocks by user-selected sectors BEFORE
  calling this engine.  Every stock passed to analyze_and_recommend() already
  belongs to a sector the user chose.  The engine scores and ranks purely on
  fundamental merit — no sector bonus/penalty or mixing logic is needed.
  Reference data structure: KIS Open API (한국투자증권) KRX sector taxonomy.
"""

import logging
import statistics
from datetime import datetime

from app.models import AnalysisResponse, StockScore, UserAnswers

logger = logging.getLogger(__name__)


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
# Upside/Downside Factor Analysis — Orangic X v3
# ---------------------------------------------------------------------------
# 10 Upside Factors + 10 Downside Factors, each scored 0~100.
# Factors are evaluated using available financial data (yfinance) and
# sector/market context.  Each factor returns a dict with:
#   key, score (0-100), active (bool), label_ko, label_en, detail_ko, detail_en
# ---------------------------------------------------------------------------

def _evaluate_upside_factors(
    stock: dict, answers: UserAnswers, all_stocks: list[dict]
) -> list[dict]:
    """Evaluate 10 upside factors for a stock."""
    factors = []

    # ── 1. 실적 개선 (Earnings Surprise) ──
    margin = _n(stock, "operating_margin")
    roe = _n(stock, "roe")
    score = 0
    detail_ko, detail_en = "", ""
    if margin > 20 and roe > 15:
        score = 85
        detail_ko = f"영업이익률 {margin:.1f}%, ROE {roe:.1f}% — 컨센서스 상회 가능성 높음"
        detail_en = f"OP margin {margin:.1f}%, ROE {roe:.1f}% — likely beats consensus"
    elif margin > 10 and roe > 10:
        score = 65
        detail_ko = f"영업이익률 {margin:.1f}%, ROE {roe:.1f}% — 양호한 실적 체력"
        detail_en = f"OP margin {margin:.1f}%, ROE {roe:.1f}% — solid earnings"
    elif margin > 5:
        score = 40
        detail_ko = f"영업이익률 {margin:.1f}% — 보통 수준"
        detail_en = f"OP margin {margin:.1f}% — average level"
    else:
        score = 15
        detail_ko = "수익성 개선 여지 제한적"
        detail_en = "Limited room for earnings improvement"
    factors.append({
        "key": "earnings_surprise", "score": score, "active": score >= 50,
        "label_ko": "실적 개선", "label_en": "Earnings Surprise",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 2. 신규 수주 및 계약 체결 ──
    mc = stock.get("market_cap", "")
    cap_big = "조" in mc
    change = _n(stock, "change_percent")
    score = 0
    if cap_big and change > 2:
        score = 70
        detail_ko = "대형주 + 최근 상승세 — 대규모 수주 기대감 반영"
        detail_en = "Large-cap + recent gains — reflects large contract expectations"
    elif cap_big:
        score = 50
        detail_ko = "대형주 안정적 매출 파이프라인 보유"
        detail_en = "Large-cap with stable revenue pipeline"
    else:
        score = 30
        detail_ko = "중소형주 — 수주 모멘텀 모니터링 필요"
        detail_en = "Small/mid-cap — monitor order momentum"
    factors.append({
        "key": "new_contracts", "score": score, "active": score >= 50,
        "label_ko": "신규 수주/계약", "label_en": "New Contracts",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 3. 신사업 진출 및 기술 혁신 ──
    category = stock.get("category", "")
    growth_sectors = {"tech", "bio", "energy", "auto"}
    score = 0
    if category in growth_sectors and margin > 10:
        score = 80
        detail_ko = f"유망 산업({category}) + 높은 수익성 — 기술 혁신 선도 가능"
        detail_en = f"Growth sector ({category}) + high margins — innovation leader"
    elif category in growth_sectors:
        score = 60
        detail_ko = f"유망 산업({category}) — 신기술/신사업 전환 기대"
        detail_en = f"Growth sector ({category}) — new tech/business pivot expected"
    else:
        score = 35
        detail_ko = "전통 산업 — 점진적 혁신 가능"
        detail_en = "Traditional sector — gradual innovation possible"
    factors.append({
        "key": "innovation", "score": score, "active": score >= 50,
        "label_ko": "기술 혁신/신사업", "label_en": "Innovation",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 4. 정부 정책 수혜 ──
    policy_sectors = {"bio": 75, "energy": 80, "auto": 70, "tech": 65}
    score = policy_sectors.get(category, 30)
    if score >= 65:
        detail_ko = f"정부 전략 산업 지정 섹터 — 정책적 수혜 기대"
        detail_en = f"Government strategic sector — policy benefit expected"
    else:
        detail_ko = "직접적 정책 수혜 제한적"
        detail_en = "Limited direct policy benefits"
    factors.append({
        "key": "government_policy", "score": score, "active": score >= 50,
        "label_ko": "정부 정책 수혜", "label_en": "Gov. Policy Benefit",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 5. M&A 및 지분 투자 ──
    pbr = _n(stock, "pbr")
    score = 0
    if pbr > 0 and pbr < 1.0:
        score = 75
        detail_ko = f"PBR {pbr:.2f}배 — 저평가로 M&A 타깃 가능성"
        detail_en = f"PBR {pbr:.2f}x — undervalued, potential M&A target"
    elif pbr > 0 and pbr < 2.0:
        score = 50
        detail_ko = f"PBR {pbr:.2f}배 — 적정 수준의 기업 가치"
        detail_en = f"PBR {pbr:.2f}x — fair enterprise value"
    else:
        score = 25
        detail_ko = "M&A 관련 모멘텀 제한적"
        detail_en = "Limited M&A momentum"
    factors.append({
        "key": "ma_investment", "score": score, "active": score >= 50,
        "label_ko": "M&A/지분투자", "label_en": "M&A / Investment",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 6. 주주 환원 정책 확대 ──
    div = _n(stock, "dividend_yield")
    score = 0
    if div > 4:
        score = 90
        detail_ko = f"배당수익률 {div:.1f}% — 적극적 주주환원"
        detail_en = f"Dividend yield {div:.1f}% — strong shareholder return"
    elif div > 2:
        score = 70
        detail_ko = f"배당수익률 {div:.1f}% — 양호한 배당 정책"
        detail_en = f"Dividend yield {div:.1f}% — good dividend policy"
    elif div > 0.5:
        score = 45
        detail_ko = f"배당수익률 {div:.1f}% — 보통 수준"
        detail_en = f"Dividend yield {div:.1f}% — moderate level"
    else:
        score = 15
        detail_ko = "배당 미지급 또는 극소 — 주주환원 미흡"
        detail_en = "No/minimal dividends — weak shareholder return"
    factors.append({
        "key": "shareholder_return", "score": score, "active": score >= 50,
        "label_ko": "주주환원 정책", "label_en": "Shareholder Return",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 7. 수급 개선 (외국인/기관 매수) ──
    # Proxy: positive momentum + large cap = institutional interest
    score = 0
    if change > 3 and cap_big:
        score = 80
        detail_ko = f"대형주 +{change:.1f}% 상승 — 기관/외국인 매수세 추정"
        detail_en = f"Large-cap +{change:.1f}% — institutional buying likely"
    elif change > 1:
        score = 55
        detail_ko = f"+{change:.1f}% 상승 — 수급 양호"
        detail_en = f"+{change:.1f}% gain — favorable supply-demand"
    elif change > -2:
        score = 35
        detail_ko = "수급 중립"
        detail_en = "Neutral supply-demand"
    else:
        score = 15
        detail_ko = f"{change:.1f}% 하락 — 수급 이탈 우려"
        detail_en = f"{change:.1f}% decline — outflow concern"
    factors.append({
        "key": "supply_demand", "score": score, "active": score >= 50,
        "label_ko": "수급 개선", "label_en": "Institutional Buying",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 8. 환율 효과 (수출 기업) ──
    export_sectors = {"tech", "auto", "manufacturing"}
    score = 0
    if category in export_sectors and cap_big:
        score = 70
        detail_ko = "수출 주도형 대기업 — 원화 약세 시 환차익 기대"
        detail_en = "Export-driven large-cap — benefits from weak KRW"
    elif category in export_sectors:
        score = 50
        detail_ko = "수출 관련 섹터 — 환율 효과 부분적 수혜"
        detail_en = "Export-related sector — partial FX benefit"
    else:
        score = 25
        detail_ko = "내수 중심 — 환율 효과 제한적"
        detail_en = "Domestic-focused — limited FX impact"
    factors.append({
        "key": "fx_effect", "score": score, "active": score >= 50,
        "label_ko": "환율 효과", "label_en": "FX Effect",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 9. 업황 회복 (Cycle Turnaround) ──
    cycle_sectors = {"tech", "energy", "manufacturing"}
    closes = _price_history_closes(stock)
    score = 0
    if category in cycle_sectors and len(closes) >= 30:
        recent_avg = statistics.mean(closes[-10:])
        older_avg = statistics.mean(closes[:10])
        if recent_avg > older_avg * 1.05:
            score = 75
            detail_ko = "업황 회복 신호 — 최근 가격 상승 추세 확인"
            detail_en = "Cycle recovery signal — recent upward price trend"
        elif recent_avg > older_avg * 0.98:
            score = 50
            detail_ko = "업황 바닥 통과 가능성"
            detail_en = "Possible cycle bottom"
        else:
            score = 25
            detail_ko = "업황 부진 지속"
            detail_en = "Sector downcycle continues"
    elif category in cycle_sectors:
        score = 40
        detail_ko = "사이클 산업 — 회복 시점 모니터링 필요"
        detail_en = "Cyclical sector — monitor recovery timing"
    else:
        score = 30
        detail_ko = "비사이클 산업"
        detail_en = "Non-cyclical sector"
    factors.append({
        "key": "cycle_turnaround", "score": score, "active": score >= 50,
        "label_ko": "업황 회복", "label_en": "Cycle Recovery",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 10. 차트 및 기술적 돌파 ──
    score = 0
    if len(closes) >= 20:
        current = closes[-1]
        ma20 = statistics.mean(closes[-20:])
        high_20 = max(closes[-20:])
        if current > ma20 * 1.03 and change > 0:
            score = 80
            detail_ko = f"20일 이평선 상회 + 상승 모멘텀 — 기술적 돌파"
            detail_en = f"Above 20-day MA + positive momentum — technical breakout"
        elif current > ma20:
            score = 55
            detail_ko = "20일 이평선 상회 — 기술적 지지"
            detail_en = "Above 20-day MA — technical support"
        elif current > ma20 * 0.95:
            score = 35
            detail_ko = "이평선 부근 — 방향성 탐색 중"
            detail_en = "Near moving average — seeking direction"
        else:
            score = 15
            detail_ko = "이평선 하회 — 기술적 약세"
            detail_en = "Below moving average — technically weak"
    else:
        score = 30
        detail_ko = "가격 데이터 부족 — 기술적 분석 제한"
        detail_en = "Insufficient price data for technical analysis"
    factors.append({
        "key": "technical_breakout", "score": score, "active": score >= 50,
        "label_ko": "기술적 돌파", "label_en": "Technical Breakout",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    return factors


def _evaluate_downside_factors(
    stock: dict, answers: UserAnswers, all_stocks: list[dict]
) -> list[dict]:
    """Evaluate 10 downside factors for a stock."""
    factors = []

    # ── 1. 실적 악화 (Earnings Shock) ──
    margin = _n(stock, "operating_margin")
    roe = _n(stock, "roe")
    score = 0
    if margin < 0:
        score = 85
        detail_ko = f"영업이익률 {margin:.1f}% — 영업 적자 상태"
        detail_en = f"OP margin {margin:.1f}% — operating loss"
    elif margin < 5 and roe < 5:
        score = 65
        detail_ko = f"영업이익률 {margin:.1f}%, ROE {roe:.1f}% — 실적 저하 위험"
        detail_en = f"OP margin {margin:.1f}%, ROE {roe:.1f}% — earnings deterioration risk"
    elif margin < 10:
        score = 35
        detail_ko = f"영업이익률 {margin:.1f}% — 보통 수준, 큰 우려 없음"
        detail_en = f"OP margin {margin:.1f}% — average, no major concern"
    else:
        score = 10
        detail_ko = "높은 수익성 유지 — 실적 쇼크 가능성 낮음"
        detail_en = "High profitability maintained — low earnings shock risk"
    factors.append({
        "key": "earnings_shock", "score": score, "active": score >= 50,
        "label_ko": "실적 악화", "label_en": "Earnings Shock",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 2. 자금 조달 부담 (유상증자/CB/BW) ──
    # Proxy: high debt + low cash flow = potential dilution risk
    debt = _n(stock, "debt_ratio")
    score = 0
    if debt > 200:
        score = 80
        detail_ko = f"부채비율 {debt:.0f}% — 유상증자/CB 발행 가능성 높음"
        detail_en = f"Debt ratio {debt:.0f}% — high dilution risk"
    elif debt > 120:
        score = 55
        detail_ko = f"부채비율 {debt:.0f}% — 자금조달 부담 존재"
        detail_en = f"Debt ratio {debt:.0f}% — financing burden exists"
    elif debt > 60:
        score = 30
        detail_ko = f"부채비율 {debt:.0f}% — 적정 수준"
        detail_en = f"Debt ratio {debt:.0f}% — manageable level"
    else:
        score = 10
        detail_ko = "건전한 재무구조 — 자금조달 위험 낮음"
        detail_en = "Healthy balance sheet — low financing risk"
    factors.append({
        "key": "dilution_risk", "score": score, "active": score >= 50,
        "label_ko": "자금조달 부담", "label_en": "Dilution Risk",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 3. 경영진 리스크 (Governance Risk) ──
    # Proxy from governance score components
    mc = stock.get("market_cap", "")
    cap_big = "조" in mc
    score = 0
    if not cap_big and debt > 100:
        score = 60
        detail_ko = "중소형주 + 높은 부채 — 지배구조 리스크 주의"
        detail_en = "Small-cap + high debt — governance risk concern"
    elif not cap_big:
        score = 40
        detail_ko = "중소형주 — 지배구조 모니터링 필요"
        detail_en = "Small-cap — monitor governance"
    else:
        score = 15
        detail_ko = "대형주 — 상대적으로 투명한 지배구조"
        detail_en = "Large-cap — relatively transparent governance"
    factors.append({
        "key": "governance_risk", "score": score, "active": score >= 50,
        "label_ko": "경영진 리스크", "label_en": "Governance Risk",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 4. 규제 및 법적 리스크 ──
    regulated_sectors = {"bio": 70, "finance": 65, "energy": 55}
    score = regulated_sectors.get(stock.get("category", ""), 25)
    if score >= 55:
        detail_ko = "규제 산업 — 정책 변동에 따른 리스크 존재"
        detail_en = "Regulated sector — policy change risk exists"
    else:
        detail_ko = "규제 리스크 상대적으로 낮음"
        detail_en = "Relatively low regulatory risk"
    factors.append({
        "key": "regulatory_risk", "score": score, "active": score >= 50,
        "label_ko": "규제/법적 리스크", "label_en": "Regulatory Risk",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 5. 재무 건전성 악화 ──
    score = 0
    if debt > 200 and margin < 5:
        score = 85
        detail_ko = f"부채비율 {debt:.0f}% + 저수익 — 재무 위기 우려"
        detail_en = f"Debt {debt:.0f}% + low profit — financial distress risk"
    elif debt > 150:
        score = 60
        detail_ko = f"부채비율 {debt:.0f}% — 재무 건전성 악화 우려"
        detail_en = f"Debt ratio {debt:.0f}% — financial health deterioration"
    elif debt > 80:
        score = 35
        detail_ko = f"부채비율 {debt:.0f}% — 보통 수준"
        detail_en = f"Debt ratio {debt:.0f}% — average level"
    else:
        score = 10
        detail_ko = "안정적 재무구조"
        detail_en = "Stable financial structure"
    factors.append({
        "key": "financial_deterioration", "score": score, "active": score >= 50,
        "label_ko": "재무 건전성 악화", "label_en": "Financial Deterioration",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 6. 시장 점유율 하락 및 경쟁 심화 ──
    # Proxy: stocks in the same sector with higher margins indicate competition
    category = stock.get("category", "")
    same_sector = [s for s in all_stocks if s.get("category") == category]
    avg_margin = statistics.mean([_n(s, "operating_margin") for s in same_sector]) if same_sector else 0
    score = 0
    if margin < avg_margin * 0.6 and avg_margin > 0:
        score = 70
        detail_ko = f"섹터 평균 대비 이익률 낮음 — 경쟁 열위 가능성"
        detail_en = f"Below sector avg margin — competitive disadvantage"
    elif margin < avg_margin * 0.85 and avg_margin > 0:
        score = 45
        detail_ko = "섹터 평균 수준 — 경쟁 심화 모니터링"
        detail_en = "Near sector average — monitor competitive dynamics"
    else:
        score = 20
        detail_ko = "경쟁력 양호 — 시장 점유율 유지 가능"
        detail_en = "Good competitiveness — market share likely maintained"
    factors.append({
        "key": "competition_risk", "score": score, "active": score >= 50,
        "label_ko": "경쟁 심화", "label_en": "Competition Risk",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 7. 원가 상승 및 비용 부담 ──
    score = 0
    if margin > 0 and margin < 8:
        score = 65
        detail_ko = f"영업이익률 {margin:.1f}% — 원가 상승 시 수익 악화 취약"
        detail_en = f"OP margin {margin:.1f}% — vulnerable to cost increases"
    elif margin >= 8 and margin < 15:
        score = 35
        detail_ko = f"영업이익률 {margin:.1f}% — 원가 부담 감내 가능"
        detail_en = f"OP margin {margin:.1f}% — can absorb cost pressure"
    elif margin >= 15:
        score = 15
        detail_ko = f"영업이익률 {margin:.1f}% — 높은 가격 결정력으로 원가 전가 가능"
        detail_en = f"OP margin {margin:.1f}% — pricing power absorbs costs"
    else:
        score = 75
        detail_ko = "영업 적자 — 비용 구조 개선 시급"
        detail_en = "Operating loss — urgent cost restructuring needed"
    factors.append({
        "key": "cost_pressure", "score": score, "active": score >= 50,
        "label_ko": "원가/비용 부담", "label_en": "Cost Pressure",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 8. 대주주 및 내부자 매도 ──
    # Proxy: rapid recent decline + small cap
    change = _n(stock, "change_percent")
    score = 0
    if change < -5 and not cap_big:
        score = 70
        detail_ko = f"중소형주 {change:.1f}% 급락 — 내부자 매도 가능성"
        detail_en = f"Small-cap {change:.1f}% drop — possible insider selling"
    elif change < -3:
        score = 50
        detail_ko = f"{change:.1f}% 하락 — 매도 압력 존재"
        detail_en = f"{change:.1f}% decline — selling pressure exists"
    elif change < 0:
        score = 25
        detail_ko = "소폭 하락 — 일반적 시장 변동 범위"
        detail_en = "Minor decline — within normal market range"
    else:
        score = 10
        detail_ko = "상승 중 — 내부자 매도 신호 없음"
        detail_en = "Rising — no insider selling signal"
    factors.append({
        "key": "insider_selling", "score": score, "active": score >= 50,
        "label_ko": "내부자 매도", "label_en": "Insider Selling",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 9. 매크로 환경 악화 (금리/환율) ──
    # Sector sensitivity to macro
    macro_sensitive = {"finance": 75, "auto": 60, "manufacturing": 55}
    score = macro_sensitive.get(category, 30)
    if score >= 55:
        detail_ko = "금리/환율 변동에 민감한 섹터 — 거시경제 리스크 존재"
        detail_en = "Macro-sensitive sector — interest rate/FX risk"
    else:
        detail_ko = "거시경제 변동에 상대적으로 둔감"
        detail_en = "Relatively insensitive to macro changes"
    factors.append({
        "key": "macro_risk", "score": score, "active": score >= 50,
        "label_ko": "매크로 리스크", "label_en": "Macro Risk",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    # ── 10. 공매도 및 수급 이탈 ──
    closes = _price_history_closes(stock)
    score = 0
    if len(closes) >= 20:
        recent_avg = statistics.mean(closes[-5:])
        ma20 = statistics.mean(closes[-20:])
        if recent_avg < ma20 * 0.95 and change < -2:
            score = 75
            detail_ko = "이평선 하회 + 하락세 — 공매도/수급 이탈 우려"
            detail_en = "Below MA + declining — short selling/outflow concern"
        elif recent_avg < ma20:
            score = 45
            detail_ko = "이평선 하회 — 수급 약화 가능성"
            detail_en = "Below MA — possible demand weakening"
        else:
            score = 15
            detail_ko = "이평선 상회 — 수급 양호"
            detail_en = "Above MA — demand healthy"
    else:
        score = 30
        detail_ko = "데이터 부족 — 수급 분석 제한"
        detail_en = "Insufficient data for flow analysis"
    factors.append({
        "key": "short_selling", "score": score, "active": score >= 50,
        "label_ko": "공매도/수급 이탈", "label_en": "Short Selling Risk",
        "detail_ko": detail_ko, "detail_en": detail_en,
    })

    return factors


def _compute_factor_summary(factors: list[dict]) -> float:
    """Compute weighted average score from a list of factors."""
    if not factors:
        return 0.0
    total = sum(f["score"] for f in factors)
    return round(total / len(factors), 1)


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

    scored: list[StockScore] = []

    # Merge all weight dimensions
    combined_weights: dict[str, float] = {}
    for src in (
        STYLE_WEIGHTS.get(answers.investment_style, {}),
        HORIZON_WEIGHTS.get(answers.investment_horizon, {}),
        AMOUNT_WEIGHTS.get(answers.investment_amount, {}),
    ):
        for k, v in src.items():
            combined_weights[k] = combined_weights.get(k, 1.0) * v

    # All stocks in stocks_data already belong to user-selected sectors
    # (pre-filtered by the router).  Score purely on fundamentals.
    for stock in stocks_data:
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

        for key in scores:
            scores[key] *= combined_weights.get(key, 1.0)
            scores[key] = min(scores[key], 100)

        total = sum(scores.values()) / len(scores)
        total = min(max(total, 0), 100)

        reason_ko, reason_en = _generate_reason(stock, scores, answers, True)
        risks_ko, risks_en = _generate_risks(stock, answers)
        catalysts_ko, catalysts_en = _generate_catalysts(stock)

        # Orangic X v3 — Upside/Downside Factor Analysis
        upside = _evaluate_upside_factors(stock, answers, stocks_data)
        downside = _evaluate_downside_factors(stock, answers, stocks_data)
        upside_total = _compute_factor_summary(upside)
        downside_total = _compute_factor_summary(downside)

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
            upside_factors=upside,
            downside_factors=downside,
            upside_score=upside_total,
            downside_score=downside_total,
            price_history=stock.get("price_history", []),
        )
        scored.append(stock_score)

    # Rank by score — all stocks are from user-selected sectors
    scored.sort(key=lambda x: x.score, reverse=True)
    top_10_items = scored[:10]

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
            "과거 실적이 미래 수익을 보장하지 않습니다. "
            "특정 증권사나 투자 플랫폼과의 이해 충돌(Conflict of Interest)이 없습니다."
        ),
        disclaimer_en=(
            "These recommendations are based on Orangic X quantitative analysis "
            "and are for reference only. Final investment decisions are the "
            "investor's responsibility. Past performance does not guarantee "
            "future returns. There is no conflict of interest with any brokerage "
            "or investment platform."
        ),
        data_sources=["Yahoo Finance (yfinance)", "KRX 섹터 분류 기준"],
        engine_version="Orangic X v3.0",
        methodology=(
            "Orangic X 엔진은 10가지 투자 계명(비즈니스 모델, 재무 상태, 수익성, "
            "산업 환경, 밸류에이션, 지배구조, 현금흐름, 성장 동력, 밸류 트렌드, "
            "리스크/모멘텀)을 기반으로 각 종목을 0~100점으로 평가합니다. "
            "추가로 10가지 상승 요인과 10가지 하락 요인을 분석하여 "
            "종목의 돈의 흐름(자금 유입/유출 가능성)을 판단합니다. "
            "모든 데이터는 Yahoo Finance API에서 실시간으로 수집되며, "
            "섹터 분류는 한국거래소(KRX) 기준을 따릅니다."
        ),
        methodology_en=(
            "The Orangic X engine scores each stock from 0 to 100 based on "
            "10 Investment Commandments: Business Model, Financials, Profitability, "
            "Industry, Valuation, Governance, Cash Flow, Growth, Valuation Trend, "
            "and Risk/Momentum. It also analyzes 10 Upside Factors and 10 Downside "
            "Factors to assess money flow potential (inflows vs. outflows). "
            "All data is sourced in real-time from Yahoo Finance API. "
            "Sector classifications follow the Korea Exchange (KRX) standard."
        ),
    )

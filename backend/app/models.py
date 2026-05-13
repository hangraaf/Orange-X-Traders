from pydantic import BaseModel, Field


class UserAnswers(BaseModel):
    investment_style: str = Field(
        ..., description="투자 성향 (안정형/균형형/공격형)"
    )
    investment_horizon: str = Field(
        ..., description="투자 기간 (단기/중기/장기)"
    )
    interest_sectors: list[str] = Field(
        ..., description="관심 산업 분야"
    )
    risk_tolerance: str = Field(
        ..., description="감내 가능한 최대 손실률"
    )
    investment_amount: str = Field(
        ..., description="투자 예정 금액 범위"
    )
    language: str = Field(default="ko", description="언어 설정 (ko/en)")


class StockScore(BaseModel):
    ticker: str
    name: str
    name_en: str
    sector: str
    sector_en: str
    current_price: int
    change_percent: float
    market_cap: str
    per: float | None = None
    pbr: float | None = None
    roe: float | None = None
    operating_margin: float | None = None
    debt_ratio: float | None = None
    dividend_yield: float | None = None
    score: float = Field(..., description="종합 점수 (0~100)")
    score_breakdown: dict[str, float] = Field(
        default_factory=dict,
        description="10가지 계명 기반 세부 점수",
    )
    recommendation_reason: str
    recommendation_reason_en: str
    risk_factors: list[str] = Field(default_factory=list)
    risk_factors_en: list[str] = Field(default_factory=list)
    growth_catalysts: list[str] = Field(default_factory=list)
    growth_catalysts_en: list[str] = Field(default_factory=list)
    upside_factors: list[dict] = Field(
        default_factory=list,
        description="상승 요인 분석 — 각 요인별 점수 및 설명",
    )
    downside_factors: list[dict] = Field(
        default_factory=list,
        description="하락 요인 분석 — 각 요인별 점수 및 설명",
    )
    upside_score: float = Field(default=0.0, description="상승 요인 종합 점수 (0~100)")
    downside_score: float = Field(default=0.0, description="하락 요인 종합 점수 (0~100)")
    price_history: list[dict] = Field(default_factory=list)


class AnalysisRequest(BaseModel):
    answers: UserAnswers


class AnalysisResponse(BaseModel):
    recommendations: list[StockScore]
    market_summary: str
    market_summary_en: str
    analysis_date: str
    disclaimer: str
    disclaimer_en: str
    data_sources: list[str] = Field(
        default_factory=lambda: ["Yahoo Finance (yfinance)", "KRX 섹터 분류 기준"],
        description="데이터 출처 목록",
    )
    engine_version: str = Field(
        default="Orangic X v3.0",
        description="분석 엔진 버전",
    )
    methodology: str = Field(
        default="",
        description="분석 방법론 요약 (한국어)",
    )
    methodology_en: str = Field(
        default="",
        description="분석 방법론 요약 (English)",
    )


class QuestionItem(BaseModel):
    id: int
    question: str
    question_en: str
    options: list[dict[str, str]]
    field_name: str


class QuestionsResponse(BaseModel):
    questions: list[QuestionItem]


class MarketOverview(BaseModel):
    kospi: dict
    kosdaq: dict
    top_gainers: list[dict]
    top_losers: list[dict]
    market_news: list[dict]

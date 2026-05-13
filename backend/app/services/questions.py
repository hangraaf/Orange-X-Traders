from app.models import QuestionItem, QuestionsResponse

QUESTIONS: list[QuestionItem] = [
    QuestionItem(
        id=1,
        question="당신의 투자 성향은 어떤 편인가요?",
        question_en="What is your investment style?",
        options=[
            {"value": "conservative", "label": "안정형 – 원금 보존이 최우선", "label_en": "Conservative – Capital preservation first"},
            {"value": "balanced", "label": "균형형 – 적당한 수익과 안정의 균형", "label_en": "Balanced – Balance between returns and stability"},
            {"value": "aggressive", "label": "공격형 – 높은 수익을 위해 리스크 감수", "label_en": "Aggressive – Willing to take risks for high returns"},
        ],
        field_name="investment_style",
    ),
    QuestionItem(
        id=2,
        question="투자 기간은 어느 정도로 생각하고 계신가요?",
        question_en="What is your planned investment horizon?",
        options=[
            {"value": "short", "label": "단기 – 1~3개월", "label_en": "Short-term – 1-3 months"},
            {"value": "medium", "label": "중기 – 3~6개월", "label_en": "Medium-term – 3-6 months"},
            {"value": "long", "label": "장기 – 6개월 이상", "label_en": "Long-term – 6+ months"},
        ],
        field_name="investment_horizon",
    ),
    QuestionItem(
        id=3,
        question="어떤 산업 분야에 관심이 있으신가요? (복수 선택 가능)",
        question_en="Which industry sectors interest you? (Multiple selection allowed)",
        options=[
            {"value": "tech", "label": "IT/반도체", "label_en": "IT/Semiconductors"},
            {"value": "bio", "label": "바이오/헬스케어", "label_en": "Bio/Healthcare"},
            {"value": "finance", "label": "금융/보험", "label_en": "Finance/Insurance"},
            {"value": "energy", "label": "에너지/화학", "label_en": "Energy/Chemicals"},
            {"value": "consumer", "label": "소비재/유통", "label_en": "Consumer/Retail"},
            {"value": "manufacturing", "label": "제조/산업재", "label_en": "Manufacturing/Industrials"},
            {"value": "entertainment", "label": "엔터/미디어", "label_en": "Entertainment/Media"},
            {"value": "auto", "label": "자동차/모빌리티", "label_en": "Automotive/Mobility"},
        ],
        field_name="interest_sectors",
    ),
    QuestionItem(
        id=4,
        question="감내할 수 있는 최대 손실률은 어느 정도인가요?",
        question_en="What is the maximum loss you can tolerate?",
        options=[
            {"value": "5", "label": "5% 이내 – 소폭 하락도 불안", "label_en": "Within 5% – Even small drops make me anxious"},
            {"value": "10", "label": "10% 이내 – 어느 정도 변동은 감수", "label_en": "Within 10% – Can handle some volatility"},
            {"value": "20", "label": "20% 이내 – 중기적 회복을 기대", "label_en": "Within 20% – Expecting mid-term recovery"},
            {"value": "30", "label": "30% 이상도 가능 – 장기 투자 관점", "label_en": "30%+ is OK – Long-term investment perspective"},
        ],
        field_name="risk_tolerance",
    ),
    QuestionItem(
        id=5,
        question="투자 예정 금액은 어느 정도인가요?",
        question_en="How much are you planning to invest?",
        options=[
            {"value": "small", "label": "100만원 미만", "label_en": "Under ₩1M (≈$750)"},
            {"value": "medium", "label": "100만원 ~ 500만원", "label_en": "₩1M – ₩5M (≈$750–$3,750)"},
            {"value": "large", "label": "500만원 ~ 2000만원", "label_en": "₩5M – ₩20M (≈$3,750–$15,000)"},
            {"value": "xlarge", "label": "2000만원 이상", "label_en": "Over ₩20M (≈$15,000+)"},
        ],
        field_name="investment_amount",
    ),
]


def get_questions() -> QuestionsResponse:
    return QuestionsResponse(questions=QUESTIONS)

"""Korean stock market data service using yfinance and KRX-classified data.

Stock classification follows KIS (한국투자증권) Open API sector taxonomy:
- KRX바이오, KRX반도체, KRX자동차, KRX에너지화학, KRX은행, KRX증권,
  KRX미디어통신, KRX건설, KRX철강 등 공식 KRX 섹터 분류 기준 적용
Reference: https://github.com/koreainvestment/open-trading-api
"""

import logging
from datetime import datetime, timedelta

import yfinance as yf

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Korean stocks classified by KRX sector taxonomy (한국투자증권 API 기준)
#
# Each stock entry includes:
#   - name / name_en: 종목명
#   - sector / sector_en: 세부 업종
#   - category: 분석 엔진용 섹터 카테고리
#   - krx_sector: KRX 공식 섹터 분류 플래그 (업종코드 기반)
#   - market: KOSPI / KOSDAQ 구분
# ---------------------------------------------------------------------------
KOREAN_STOCKS: dict[str, dict] = {
    # =========================================================================
    # IT/반도체 (tech) — KRX반도체 + IT서비스/플랫폼/전자부품
    # =========================================================================
    "005930.KS": {
        "name": "삼성전자",
        "name_en": "Samsung Electronics",
        "sector": "IT/반도체",
        "sector_en": "IT/Semiconductors",
        "category": "tech",
        "krx_sector": "KRX반도체",
        "market": "KOSPI",
    },
    "000660.KS": {
        "name": "SK하이닉스",
        "name_en": "SK Hynix",
        "sector": "IT/반도체",
        "sector_en": "IT/Semiconductors",
        "category": "tech",
        "krx_sector": "KRX반도체",
        "market": "KOSPI",
    },
    "035420.KS": {
        "name": "NAVER",
        "name_en": "NAVER",
        "sector": "IT/플랫폼",
        "sector_en": "IT/Platform",
        "category": "tech",
        "krx_sector": "소프트웨어",
        "market": "KOSPI",
    },
    "035720.KS": {
        "name": "카카오",
        "name_en": "Kakao",
        "sector": "IT/플랫폼",
        "sector_en": "IT/Platform",
        "category": "tech",
        "krx_sector": "소프트웨어",
        "market": "KOSPI",
    },
    "009150.KS": {
        "name": "삼성전기",
        "name_en": "Samsung Electro-Mechanics",
        "sector": "IT/전자부품",
        "sector_en": "IT/Electronic Components",
        "category": "tech",
        "krx_sector": "KRX반도체",
        "market": "KOSPI",
    },
    "017670.KS": {
        "name": "SK텔레콤",
        "name_en": "SK Telecom",
        "sector": "통신",
        "sector_en": "Telecom",
        "category": "tech",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "030200.KS": {
        "name": "KT",
        "name_en": "KT Corp",
        "sector": "통신",
        "sector_en": "Telecom",
        "category": "tech",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "018260.KS": {
        "name": "삼성에스디에스",
        "name_en": "Samsung SDS",
        "sector": "IT서비스",
        "sector_en": "IT Services",
        "category": "tech",
        "krx_sector": "소프트웨어",
        "market": "KOSPI",
    },
    "377300.KS": {
        "name": "카카오페이",
        "name_en": "Kakao Pay",
        "sector": "핀테크",
        "sector_en": "Fintech",
        "category": "tech",
        "krx_sector": "소프트웨어",
        "market": "KOSPI",
    },
    "036570.KS": {
        "name": "엔씨소프트",
        "name_en": "NCSoft",
        "sector": "게임/소프트웨어",
        "sector_en": "Gaming/Software",
        "category": "tech",
        "krx_sector": "소프트웨어",
        "market": "KOSPI",
    },
    "042700.KS": {
        "name": "한미반도체",
        "name_en": "Hanmi Semiconductor",
        "sector": "IT/반도체장비",
        "sector_en": "Semiconductor Equipment",
        "category": "tech",
        "krx_sector": "KRX반도체",
        "market": "KOSPI",
    },
    "402340.KS": {
        "name": "SK스퀘어",
        "name_en": "SK Square",
        "sector": "IT/투자",
        "sector_en": "IT/Investment",
        "category": "tech",
        "krx_sector": "소프트웨어",
        "market": "KOSPI",
    },

    # =========================================================================
    # 바이오/헬스케어 (bio) — KRX바이오
    # =========================================================================
    "207940.KS": {
        "name": "삼성바이오로직스",
        "name_en": "Samsung Biologics",
        "sector": "바이오/CMO",
        "sector_en": "Bio/CMO",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "068270.KS": {
        "name": "셀트리온",
        "name_en": "Celltrion",
        "sector": "바이오/바이오시밀러",
        "sector_en": "Bio/Biosimilar",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "326030.KS": {
        "name": "SK바이오팜",
        "name_en": "SK Biopharmaceuticals",
        "sector": "바이오/신약개발",
        "sector_en": "Bio/Drug Development",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "000100.KS": {
        "name": "유한양행",
        "name_en": "Yuhan Corp",
        "sector": "제약",
        "sector_en": "Pharmaceuticals",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "128940.KS": {
        "name": "한미약품",
        "name_en": "Hanmi Pharm",
        "sector": "제약",
        "sector_en": "Pharmaceuticals",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "006280.KS": {
        "name": "녹십자",
        "name_en": "GC Biopharma",
        "sector": "바이오/혈액제제",
        "sector_en": "Bio/Blood Products",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "069620.KS": {
        "name": "대웅제약",
        "name_en": "Daewoong Pharmaceutical",
        "sector": "제약",
        "sector_en": "Pharmaceuticals",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "185750.KS": {
        "name": "종근당",
        "name_en": "Chong Kun Dang",
        "sector": "제약",
        "sector_en": "Pharmaceuticals",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "302440.KS": {
        "name": "SK바이오사이언스",
        "name_en": "SK Bioscience",
        "sector": "바이오/백신",
        "sector_en": "Bio/Vaccines",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "145720.KS": {
        "name": "덴티움",
        "name_en": "Dentium",
        "sector": "헬스케어/의료기기",
        "sector_en": "Healthcare/Medical Devices",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSPI",
    },
    "196170.KQ": {
        "name": "알테오젠",
        "name_en": "Alteogen",
        "sector": "바이오/플랫폼기술",
        "sector_en": "Bio/Platform Technology",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSDAQ",
    },
    "214150.KQ": {
        "name": "클래시스",
        "name_en": "Classys",
        "sector": "헬스케어/의료기기",
        "sector_en": "Healthcare/Medical Devices",
        "category": "bio",
        "krx_sector": "KRX바이오",
        "market": "KOSDAQ",
    },

    # =========================================================================
    # 금융/보험 (finance) — KRX은행 + KRX증권 + KRX섹터_보험
    # =========================================================================
    "105560.KS": {
        "name": "KB금융",
        "name_en": "KB Financial Group",
        "sector": "금융/은행",
        "sector_en": "Finance/Banking",
        "category": "finance",
        "krx_sector": "KRX은행",
        "market": "KOSPI",
    },
    "055550.KS": {
        "name": "신한지주",
        "name_en": "Shinhan Financial",
        "sector": "금융/은행",
        "sector_en": "Finance/Banking",
        "category": "finance",
        "krx_sector": "KRX은행",
        "market": "KOSPI",
    },
    "086790.KS": {
        "name": "하나금융지주",
        "name_en": "Hana Financial Group",
        "sector": "금융/은행",
        "sector_en": "Finance/Banking",
        "category": "finance",
        "krx_sector": "KRX은행",
        "market": "KOSPI",
    },
    "316140.KS": {
        "name": "우리금융지주",
        "name_en": "Woori Financial Group",
        "sector": "금융/은행",
        "sector_en": "Finance/Banking",
        "category": "finance",
        "krx_sector": "KRX은행",
        "market": "KOSPI",
    },
    "032830.KS": {
        "name": "삼성생명",
        "name_en": "Samsung Life Insurance",
        "sector": "금융/보험",
        "sector_en": "Finance/Insurance",
        "category": "finance",
        "krx_sector": "KRX섹터_보험",
        "market": "KOSPI",
    },
    "000810.KS": {
        "name": "삼성화재",
        "name_en": "Samsung Fire & Marine",
        "sector": "금융/보험",
        "sector_en": "Finance/Insurance",
        "category": "finance",
        "krx_sector": "KRX섹터_보험",
        "market": "KOSPI",
    },
    "138930.KS": {
        "name": "BNK금융지주",
        "name_en": "BNK Financial Group",
        "sector": "금융/은행",
        "sector_en": "Finance/Banking",
        "category": "finance",
        "krx_sector": "KRX은행",
        "market": "KOSPI",
    },
    "024110.KS": {
        "name": "기업은행",
        "name_en": "Industrial Bank of Korea",
        "sector": "금융/은행",
        "sector_en": "Finance/Banking",
        "category": "finance",
        "krx_sector": "KRX은행",
        "market": "KOSPI",
    },
    "003540.KS": {
        "name": "대신증권",
        "name_en": "Daishin Securities",
        "sector": "금융/증권",
        "sector_en": "Finance/Securities",
        "category": "finance",
        "krx_sector": "KRX증권",
        "market": "KOSPI",
    },
    "005830.KS": {
        "name": "DB손해보험",
        "name_en": "DB Insurance",
        "sector": "금융/보험",
        "sector_en": "Finance/Insurance",
        "category": "finance",
        "krx_sector": "KRX섹터_보험",
        "market": "KOSPI",
    },
    "039490.KS": {
        "name": "키움증권",
        "name_en": "Kiwoom Securities",
        "sector": "금융/증권",
        "sector_en": "Finance/Securities",
        "category": "finance",
        "krx_sector": "KRX증권",
        "market": "KOSPI",
    },
    "016360.KS": {
        "name": "삼성증권",
        "name_en": "Samsung Securities",
        "sector": "금융/증권",
        "sector_en": "Finance/Securities",
        "category": "finance",
        "krx_sector": "KRX증권",
        "market": "KOSPI",
    },

    # =========================================================================
    # 에너지/화학 (energy) — KRX에너지화학
    # =========================================================================
    "051910.KS": {
        "name": "LG화학",
        "name_en": "LG Chem",
        "sector": "에너지/화학",
        "sector_en": "Energy/Chemicals",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "006400.KS": {
        "name": "삼성SDI",
        "name_en": "Samsung SDI",
        "sector": "에너지/배터리",
        "sector_en": "Energy/Battery",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "003670.KS": {
        "name": "포스코퓨처엠",
        "name_en": "POSCO Future M",
        "sector": "소재/배터리",
        "sector_en": "Materials/Battery",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "034730.KS": {
        "name": "SK",
        "name_en": "SK Inc",
        "sector": "에너지/지주",
        "sector_en": "Energy/Holdings",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "010950.KS": {
        "name": "S-Oil",
        "name_en": "S-Oil",
        "sector": "에너지/정유",
        "sector_en": "Energy/Refining",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "011170.KS": {
        "name": "롯데케미칼",
        "name_en": "Lotte Chemical",
        "sector": "에너지/화학",
        "sector_en": "Energy/Chemicals",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "006650.KS": {
        "name": "대한유화",
        "name_en": "Korea Petrochemical",
        "sector": "에너지/화학",
        "sector_en": "Energy/Chemicals",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "078930.KS": {
        "name": "GS",
        "name_en": "GS Holdings",
        "sector": "에너지/지주",
        "sector_en": "Energy/Holdings",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "267250.KS": {
        "name": "HD현대",
        "name_en": "HD Hyundai",
        "sector": "에너지/조선",
        "sector_en": "Energy/Shipbuilding",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "247540.KS": {
        "name": "에코프로비엠",
        "name_en": "EcoPro BM",
        "sector": "에너지/2차전지소재",
        "sector_en": "Energy/Battery Materials",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },
    "086520.KS": {
        "name": "에코프로",
        "name_en": "EcoPro",
        "sector": "에너지/2차전지",
        "sector_en": "Energy/Secondary Battery",
        "category": "energy",
        "krx_sector": "KRX에너지화학",
        "market": "KOSPI",
    },

    # =========================================================================
    # 소비재/유통 (consumer)
    # =========================================================================
    "066570.KS": {
        "name": "LG전자",
        "name_en": "LG Electronics",
        "sector": "전자/가전",
        "sector_en": "Electronics/Appliances",
        "category": "consumer",
        "krx_sector": "전기전자",
        "market": "KOSPI",
    },
    "090430.KS": {
        "name": "아모레퍼시픽",
        "name_en": "Amorepacific",
        "sector": "소비재/화장품",
        "sector_en": "Consumer/Cosmetics",
        "category": "consumer",
        "krx_sector": "소비재",
        "market": "KOSPI",
    },
    "004170.KS": {
        "name": "신세계",
        "name_en": "Shinsegae",
        "sector": "유통/백화점",
        "sector_en": "Retail/Department Store",
        "category": "consumer",
        "krx_sector": "유통",
        "market": "KOSPI",
    },
    "023530.KS": {
        "name": "롯데쇼핑",
        "name_en": "Lotte Shopping",
        "sector": "유통/종합",
        "sector_en": "Retail/General",
        "category": "consumer",
        "krx_sector": "유통",
        "market": "KOSPI",
    },
    "097950.KS": {
        "name": "CJ제일제당",
        "name_en": "CJ CheilJedang",
        "sector": "소비재/식품",
        "sector_en": "Consumer/Food",
        "category": "consumer",
        "krx_sector": "소비재",
        "market": "KOSPI",
    },
    "051900.KS": {
        "name": "LG생활건강",
        "name_en": "LG H&H",
        "sector": "소비재/생활용품",
        "sector_en": "Consumer/Household",
        "category": "consumer",
        "krx_sector": "소비재",
        "market": "KOSPI",
    },
    "282330.KS": {
        "name": "BGF리테일",
        "name_en": "BGF Retail",
        "sector": "유통/편의점",
        "sector_en": "Retail/Convenience",
        "category": "consumer",
        "krx_sector": "유통",
        "market": "KOSPI",
    },
    "004990.KS": {
        "name": "롯데지주",
        "name_en": "Lotte Holdings",
        "sector": "소비재/지주",
        "sector_en": "Consumer/Holdings",
        "category": "consumer",
        "krx_sector": "소비재",
        "market": "KOSPI",
    },
    "271560.KS": {
        "name": "오리온",
        "name_en": "Orion",
        "sector": "소비재/식품",
        "sector_en": "Consumer/Food",
        "category": "consumer",
        "krx_sector": "소비재",
        "market": "KOSPI",
    },
    "007310.KS": {
        "name": "오뚜기",
        "name_en": "Ottogi",
        "sector": "소비재/식품",
        "sector_en": "Consumer/Food",
        "category": "consumer",
        "krx_sector": "소비재",
        "market": "KOSPI",
    },

    # =========================================================================
    # 제조/산업재 (manufacturing) — KRX철강 + KRX건설
    # =========================================================================
    "028260.KS": {
        "name": "삼성물산",
        "name_en": "Samsung C&T",
        "sector": "제조/건설",
        "sector_en": "Manufacturing/Construction",
        "category": "manufacturing",
        "krx_sector": "KRX건설",
        "market": "KOSPI",
    },
    "003550.KS": {
        "name": "LG",
        "name_en": "LG Corp",
        "sector": "지주회사",
        "sector_en": "Holding Company",
        "category": "manufacturing",
        "krx_sector": "지주회사",
        "market": "KOSPI",
    },
    "010130.KS": {
        "name": "고려아연",
        "name_en": "Korea Zinc",
        "sector": "소재/비철금속",
        "sector_en": "Materials/Non-ferrous Metals",
        "category": "manufacturing",
        "krx_sector": "KRX철강",
        "market": "KOSPI",
    },
    "004020.KS": {
        "name": "현대제철",
        "name_en": "Hyundai Steel",
        "sector": "철강",
        "sector_en": "Steel",
        "category": "manufacturing",
        "krx_sector": "KRX철강",
        "market": "KOSPI",
    },
    "005490.KS": {
        "name": "POSCO홀딩스",
        "name_en": "POSCO Holdings",
        "sector": "철강/지주",
        "sector_en": "Steel/Holdings",
        "category": "manufacturing",
        "krx_sector": "KRX철강",
        "market": "KOSPI",
    },
    "000210.KS": {
        "name": "DL",
        "name_en": "DL Holdings",
        "sector": "건설/지주",
        "sector_en": "Construction/Holdings",
        "category": "manufacturing",
        "krx_sector": "KRX건설",
        "market": "KOSPI",
    },
    "000720.KS": {
        "name": "현대건설",
        "name_en": "Hyundai E&C",
        "sector": "건설",
        "sector_en": "Construction",
        "category": "manufacturing",
        "krx_sector": "KRX건설",
        "market": "KOSPI",
    },
    "006360.KS": {
        "name": "GS건설",
        "name_en": "GS E&C",
        "sector": "건설",
        "sector_en": "Construction",
        "category": "manufacturing",
        "krx_sector": "KRX건설",
        "market": "KOSPI",
    },
    "047050.KS": {
        "name": "포스코인터내셔널",
        "name_en": "POSCO International",
        "sector": "제조/무역",
        "sector_en": "Manufacturing/Trading",
        "category": "manufacturing",
        "krx_sector": "KRX철강",
        "market": "KOSPI",
    },
    "042660.KS": {
        "name": "한화오션",
        "name_en": "Hanwha Ocean",
        "sector": "조선/해양",
        "sector_en": "Shipbuilding/Marine",
        "category": "manufacturing",
        "krx_sector": "KRX선박",
        "market": "KOSPI",
    },
    "329180.KS": {
        "name": "HD현대중공업",
        "name_en": "HD Hyundai Heavy Industries",
        "sector": "조선/중공업",
        "sector_en": "Shipbuilding/Heavy Industries",
        "category": "manufacturing",
        "krx_sector": "KRX선박",
        "market": "KOSPI",
    },
    "009540.KS": {
        "name": "HD한국조선해양",
        "name_en": "HD Korea Shipbuilding",
        "sector": "조선/지주",
        "sector_en": "Shipbuilding/Holdings",
        "category": "manufacturing",
        "krx_sector": "KRX선박",
        "market": "KOSPI",
    },

    # =========================================================================
    # 엔터/미디어 (entertainment) — KRX미디어통신
    # =========================================================================
    "259960.KS": {
        "name": "크래프톤",
        "name_en": "Krafton",
        "sector": "게임",
        "sector_en": "Gaming",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "352820.KS": {
        "name": "하이브",
        "name_en": "HYBE",
        "sector": "엔터테인먼트",
        "sector_en": "Entertainment",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "041510.KS": {
        "name": "에스엠",
        "name_en": "SM Entertainment",
        "sector": "엔터테인먼트",
        "sector_en": "Entertainment",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "122870.KS": {
        "name": "와이지엔터테인먼트",
        "name_en": "YG Entertainment",
        "sector": "엔터테인먼트",
        "sector_en": "Entertainment",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "079160.KS": {
        "name": "CJ CGV",
        "name_en": "CJ CGV",
        "sector": "미디어/영화",
        "sector_en": "Media/Cinema",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "034120.KS": {
        "name": "SBS",
        "name_en": "SBS",
        "sector": "미디어/방송",
        "sector_en": "Media/Broadcasting",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "035900.KS": {
        "name": "JYP Ent.",
        "name_en": "JYP Entertainment",
        "sector": "엔터테인먼트",
        "sector_en": "Entertainment",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "263750.KS": {
        "name": "펄어비스",
        "name_en": "Pearl Abyss",
        "sector": "게임",
        "sector_en": "Gaming",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },
    "112040.KQ": {
        "name": "위메이드",
        "name_en": "Wemade",
        "sector": "게임",
        "sector_en": "Gaming",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSDAQ",
    },
    "293490.KS": {
        "name": "카카오게임즈",
        "name_en": "Kakao Games",
        "sector": "게임",
        "sector_en": "Gaming",
        "category": "entertainment",
        "krx_sector": "KRX미디어통신",
        "market": "KOSPI",
    },

    # =========================================================================
    # 자동차/모빌리티 (auto) — KRX자동차
    # =========================================================================
    "005380.KS": {
        "name": "현대자동차",
        "name_en": "Hyundai Motor",
        "sector": "자동차",
        "sector_en": "Automotive",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "000270.KS": {
        "name": "기아",
        "name_en": "Kia",
        "sector": "자동차",
        "sector_en": "Automotive",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "012330.KS": {
        "name": "현대모비스",
        "name_en": "Hyundai Mobis",
        "sector": "자동차부품",
        "sector_en": "Auto Parts",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "161390.KS": {
        "name": "한국타이어앤테크놀로지",
        "name_en": "Hankook Tire",
        "sector": "자동차/타이어",
        "sector_en": "Automotive/Tires",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "298040.KS": {
        "name": "효성중공업",
        "name_en": "Hyosung Heavy Industries",
        "sector": "자동차/전력기기",
        "sector_en": "Automotive/Power Equipment",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "018880.KS": {
        "name": "한온시스템",
        "name_en": "Hanon Systems",
        "sector": "자동차부품/열관리",
        "sector_en": "Auto Parts/Thermal",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "011210.KS": {
        "name": "현대위아",
        "name_en": "Hyundai WIA",
        "sector": "자동차부품/방산",
        "sector_en": "Auto Parts/Defense",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "204320.KS": {
        "name": "만도",
        "name_en": "Mando",
        "sector": "자동차부품/전장",
        "sector_en": "Auto Parts/Electronics",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "241560.KQ": {
        "name": "두산밥캣",
        "name_en": "Doosan Bobcat",
        "sector": "자동차/건설기계",
        "sector_en": "Automotive/Construction Equipment",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
    },
    "064350.KS": {
        "name": "현대로템",
        "name_en": "Hyundai Rotem",
        "sector": "자동차/철도차량",
        "sector_en": "Automotive/Railway",
        "category": "auto",
        "krx_sector": "KRX자동차",
        "market": "KOSPI",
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


def fetch_sector_stocks(categories: list[str]) -> list[dict]:
    """Fetch data only for stocks matching the given sector categories.

    This is the key function for the strict sector filtering approach:
    only stocks from user-selected sectors are fetched and analysed.
    """
    results = []
    for ticker, meta in KOREAN_STOCKS.items():
        if meta["category"] in categories:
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

# Orange X Traders

AI 기반 주식 종목 추천 플랫폼 – **10가지 투자 계명**에 따라 향후 3개월 내 유망한 종목을 분석합니다.

## Features

- **AI 5가지 질문** – 사용자의 투자 성향, 관심 섹터, 리스크 허용 범위를 파악
- **10가지 투자 계명 분석** – 비즈니스 모델, 재무 상태, 수익성, 밸류에이션 등 종합 평가
- **Top 10 종목 추천** – 점수 기반 상위 10개 종목 추천 및 상세 분석 제공
- **실시간 데이터** – yfinance를 통한 한국 주식 시장 실시간 데이터
- **뉴스 분석** – 시장 관련 뉴스 및 센티멘트 제공
- **한/영 전환** – 한국어 기본, 영문 서비스 버튼 전환 지원

## Design Philosophy

Dieter Rams의 10가지 좋은 디자인 원칙에 영감을 받은 UI:
- Off-white 배경 (`#f5f3ef`)
- 물빠진 오렌지 (`#d4956a`) 포인트 컬러
- 미니멀하고 사용자 친화적인 인터페이스
- 주식 초보에게 친화적인 차트와 분석 도구

## Tech Stack

- **Backend**: FastAPI + yfinance
- **Frontend**: Vanilla HTML/CSS/JS (Pretendard 폰트)
- **Charts**: Canvas API (custom mini-charts)

## Quick Start

```bash
# Backend
cd backend
pip install -e .
uvicorn app.main:app --reload --port 8000

# Open http://localhost:8000
```

## Project Structure

```
orange-x-traders/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app entry
│   │   ├── models.py            # Pydantic models
│   │   ├── routers/
│   │   │   ├── analysis.py      # Analysis & recommendation endpoints
│   │   │   └── stocks.py        # Stock data & market endpoints
│   │   └── services/
│   │       ├── questions.py     # AI question definitions
│   │       ├── recommender.py   # 10 Commandments scoring engine
│   │       ├── stock_data.py    # yfinance data fetching
│   │       └── news_service.py  # Market news service
│   └── pyproject.toml
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   └── js/
│       ├── app.js               # Main application logic
│       ├── i18n.js              # Korean/English translations
│       └── charts.js            # Canvas chart rendering
└── README.md
```

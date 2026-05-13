/* ==========================================================================
   Internationalization – Korean / English
   ========================================================================== */

const I18N = {
  ko: {
    brandName: '<span class="brand-orange">Orange</span> X Traders',
    tagline: '10가지 투자 계명 기반 AI 종목 추천',
    loading: '분석 중입니다...',
    loadingDetail: '10가지 투자 계명에 따라 종목을 분석하고 있습니다',
    analysisTitle: '분석 결과',
    recommendationTitle: '추천 종목',
    newsTitle: '시장 뉴스',
    score: '종합 점수',
    restart: '다시 분석하기',
    next: '다음',
    prev: '이전',
    submit: '분석 시작',
    langBtn: 'EN',
    disclaimer: '투자 유의사항',
    profileTitle: '나의 투자 프로필',
    profileStyle: '투자 성향',
    profileHorizon: '투자 기간',
    profileSectors: '관심 섹터',
    profileRisk: '최대 손실 허용',
    profileAmount: '투자 금액',
    price: '현재가',
    marketCap: '시가총액',
    expand: '상세 보기',
    collapse: '접기',
    breakdownTitle: '10가지 계명 점수',
    reasonTitle: '추천 사유',
    riskTitle: '리스크 요인',
    catalystTitle: '성장 동력',
    upsideTitle: '📈 상승 요인 분석',
    downsideTitle: '📉 하락 요인 분석',
    upsideScore: '상승 확률',
    downsideScore: '하락 위험',
    factorActive: '활성',
    factorInactive: '비활성',
    dataSourceLabel: '데이터 출처',
    engineVersionLabel: '분석 엔진',
    methodologyTitle: '📋 분석 방법론',
    methodologyToggle: '분석 기준 보기',
    methodologyClose: '접기',
    dataUnavailable: '데이터 제공 불가 (Yahoo Finance)',
    noConflict: '이해 충돌 없음',
    scoreLabels: {
      business_model: '비즈니스 모델',
      financials: '재무 상태',
      profitability: '수익성',
      industry: '산업 환경',
      valuation: '밸류에이션',
      governance: '지배구조',
      cashflow: '현금흐름',
      growth: '성장 동력',
      valuation_trend: '밸류 트렌드',
      risk_momentum: '리스크/모멘텀',
    },
  },
  en: {
    brandName: '<span class="brand-orange">Orange</span> X Traders',
    tagline: 'AI Stock Picks Based on 10 Investment Commandments',
    loading: 'Analyzing...',
    loadingDetail: 'Evaluating stocks using the 10 Investment Commandments',
    analysisTitle: 'Analysis Results',
    recommendationTitle: 'Recommended Stocks',
    newsTitle: 'Market News',
    score: 'Total Score',
    restart: 'Analyze Again',
    next: 'Next',
    prev: 'Previous',
    submit: 'Start Analysis',
    langBtn: '한국어',
    disclaimer: 'Investment Disclaimer',
    profileTitle: 'My Investment Profile',
    profileStyle: 'Investment Style',
    profileHorizon: 'Investment Horizon',
    profileSectors: 'Sectors of Interest',
    profileRisk: 'Max Loss Tolerance',
    profileAmount: 'Investment Amount',
    price: 'Price',
    marketCap: 'Market Cap',
    expand: 'Details',
    collapse: 'Close',
    breakdownTitle: '10 Commandments Score',
    reasonTitle: 'Recommendation Reason',
    riskTitle: 'Risk Factors',
    catalystTitle: 'Growth Catalysts',
    upsideTitle: '📈 Upside Factors',
    downsideTitle: '📉 Downside Factors',
    upsideScore: 'Upside Probability',
    downsideScore: 'Downside Risk',
    factorActive: 'Active',
    factorInactive: 'Inactive',
    dataSourceLabel: 'Data Source',
    engineVersionLabel: 'Engine',
    methodologyTitle: '📋 Analysis Methodology',
    methodologyToggle: 'View Methodology',
    methodologyClose: 'Close',
    dataUnavailable: 'Data unavailable (Yahoo Finance)',
    noConflict: 'No conflict of interest',
    scoreLabels: {
      business_model: 'Business Model',
      financials: 'Financials',
      profitability: 'Profitability',
      industry: 'Industry',
      valuation: 'Valuation',
      governance: 'Governance',
      cashflow: 'Cash Flow',
      growth: 'Growth',
      valuation_trend: 'Val. Trend',
      risk_momentum: 'Risk/Momentum',
    },
  },
};

let currentLang = 'ko';

function t(key) {
  const keys = key.split('.');
  let val = I18N[currentLang];
  for (const k of keys) {
    if (val && typeof val === 'object') val = val[k];
    else return key;
  }
  return val || key;
}

function setLang(lang) {
  currentLang = lang;
}

function getLang() {
  return currentLang;
}

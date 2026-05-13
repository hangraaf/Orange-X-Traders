/* ==========================================================================
   Orange X Traders – Main Application
   ========================================================================== */

const API_BASE = '/api';
let questions = [];
let currentStep = 0;
let answers = {};
let analysisResult = null;

/* ---------- Init ---------- */
document.addEventListener('DOMContentLoaded', async () => {
  await loadQuestions();
  renderQuestion();
  setupLangToggle();
});

/* ---------- Data Fetching ---------- */
async function loadQuestions() {
  try {
    const res = await fetch(`${API_BASE}/questions`);
    const data = await res.json();
    questions = data.questions;
  } catch (e) {
    console.error('Failed to load questions:', e);
    // Fallback handled by empty questions array
  }
}

async function submitAnalysis() {
  showLoading();

  const payload = {
    answers: {
      investment_style: answers.investment_style || 'balanced',
      investment_horizon: answers.investment_horizon || 'medium',
      interest_sectors: answers.interest_sectors || ['tech'],
      risk_tolerance: answers.risk_tolerance || '10',
      investment_amount: answers.investment_amount || 'medium',
      language: getLang(),
    },
  };

  try {
    const res = await fetch(`${API_BASE}/analyze`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    analysisResult = await res.json();
    showResults();
  } catch (e) {
    console.error('Analysis failed:', e);
    alert(getLang() === 'ko'
      ? '분석 중 오류가 발생했습니다. 다시 시도해주세요.'
      : 'Analysis failed. Please try again.');
    showLanding();
  }
}

/* ---------- Question Rendering ---------- */
function renderQuestion() {
  if (!questions.length) return;
  const q = questions[currentStep];
  const lang = getLang();
  const isMulti = q.field_name === 'interest_sectors';

  const questionLabel = document.getElementById('questionLabel');
  const questionSub = document.getElementById('questionSub');
  const optionsContainer = document.getElementById('optionsContainer');
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');

  questionLabel.textContent = lang === 'ko' ? q.question : q.question_en;
  questionSub.textContent = `${currentStep + 1} / ${questions.length}`;

  optionsContainer.innerHTML = '';

  q.options.forEach(opt => {
    const btn = document.createElement('button');
    btn.className = `option-btn${isMulti ? ' multi' : ''}`;
    btn.innerHTML = `
      <span class="option-indicator"></span>
      <span>${lang === 'ko' ? opt.label : opt.label_en}</span>
    `;

    // Check if already selected
    if (isMulti) {
      const selected = answers[q.field_name] || [];
      if (selected.includes(opt.value)) btn.classList.add('selected');
    } else {
      if (answers[q.field_name] === opt.value) btn.classList.add('selected');
    }

    btn.addEventListener('click', () => {
      if (isMulti) {
        if (!answers[q.field_name]) answers[q.field_name] = [];
        const idx = answers[q.field_name].indexOf(opt.value);
        if (idx >= 0) {
          answers[q.field_name].splice(idx, 1);
          btn.classList.remove('selected');
        } else {
          answers[q.field_name].push(opt.value);
          btn.classList.add('selected');
        }
      } else {
        answers[q.field_name] = opt.value;
        optionsContainer.querySelectorAll('.option-btn').forEach(b => b.classList.remove('selected'));
        btn.classList.add('selected');

        // Auto-advance after short delay
        if (currentStep < questions.length - 1) {
          setTimeout(() => nextQuestion(), 300);
        }
      }
      updateNavButtons();
    });

    optionsContainer.appendChild(btn);
  });

  // Progress dots
  renderProgressDots();
  updateNavButtons();
}

function renderProgressDots() {
  const dotsContainer = document.getElementById('progressDots');
  dotsContainer.innerHTML = '';
  questions.forEach((_, i) => {
    const dot = document.createElement('span');
    dot.className = 'dot';
    if (i === currentStep) dot.classList.add('active');
    else if (i < currentStep) dot.classList.add('completed');
    dotsContainer.appendChild(dot);
  });
}

function updateNavButtons() {
  const prevBtn = document.getElementById('prevBtn');
  const nextBtn = document.getElementById('nextBtn');

  prevBtn.disabled = currentStep === 0;

  const isLast = currentStep === questions.length - 1;
  const hasAnswer = !!answers[questions[currentStep]?.field_name];
  const lang = getLang();

  nextBtn.textContent = isLast ? t('submit') : t('next');
  nextBtn.className = isLast ? 'nav-btn primary' : 'nav-btn';
  nextBtn.disabled = !hasAnswer;

  // If multi-select, require at least one selection
  if (questions[currentStep]?.field_name === 'interest_sectors') {
    const selected = answers.interest_sectors || [];
    nextBtn.disabled = selected.length === 0;
  }
}

function nextQuestion() {
  if (currentStep < questions.length - 1) {
    currentStep++;
    renderQuestion();
    animateTransition();
  } else {
    submitAnalysis();
  }
}

function prevQuestion() {
  if (currentStep > 0) {
    currentStep--;
    renderQuestion();
    animateTransition();
  }
}

function animateTransition() {
  const container = document.querySelector('.search-container');
  container.classList.remove('fade-in');
  void container.offsetWidth; // force reflow
  container.classList.add('fade-in');
}

/* ---------- Views ---------- */
function showLanding() {
  document.getElementById('landing').style.display = 'flex';
  document.getElementById('loading').style.display = 'none';
  document.getElementById('results').style.display = 'none';
}

function showLoading() {
  document.getElementById('landing').style.display = 'none';
  document.getElementById('loading').style.display = 'flex';
  document.getElementById('results').style.display = 'none';

  document.getElementById('loadingText').textContent = t('loading');
  document.getElementById('loadingSubtext').textContent = t('loadingDetail');
}

function showResults() {
  document.getElementById('landing').style.display = 'none';
  document.getElementById('loading').style.display = 'none';
  document.getElementById('results').style.display = 'block';
  renderResults();
}

/* ---------- User Profile ---------- */
const ANSWER_LABELS = {
  investment_style: {
    ko: { conservative: '안정형', balanced: '균형형', aggressive: '공격형' },
    en: { conservative: 'Conservative', balanced: 'Balanced', aggressive: 'Aggressive' },
  },
  investment_horizon: {
    ko: { short: '단기 (1~3개월)', medium: '중기 (3~6개월)', long: '장기 (6개월+)' },
    en: { short: 'Short (1-3 mo)', medium: 'Medium (3-6 mo)', long: 'Long (6+ mo)' },
  },
  interest_sectors: {
    ko: { tech: 'IT/반도체', bio: '바이오/헬스케어', finance: '금융/보험', energy: '에너지/화학', consumer: '소비재/유통', manufacturing: '제조/산업재', entertainment: '엔터/미디어', auto: '자동차/모빌리티' },
    en: { tech: 'IT/Semiconductors', bio: 'Bio/Healthcare', finance: 'Finance', energy: 'Energy', consumer: 'Consumer', manufacturing: 'Manufacturing', entertainment: 'Entertainment', auto: 'Automotive' },
  },
  risk_tolerance: {
    ko: { '5': '5% 이내', '10': '10% 이내', '20': '20% 이내', '30': '30% 이상' },
    en: { '5': 'Within 5%', '10': 'Within 10%', '20': 'Within 20%', '30': '30%+' },
  },
  investment_amount: {
    ko: { small: '100만원 미만', medium: '100~500만원', large: '500~2000만원', xlarge: '2000만원 이상' },
    en: { small: 'Under ₩1M', medium: '₩1M–₩5M', large: '₩5M–₩20M', xlarge: 'Over ₩20M' },
  },
};

function renderUserProfile() {
  const lang = getLang();
  const grid = document.getElementById('profileGrid');
  grid.innerHTML = '';
  document.getElementById('profileTitle').textContent = t('profileTitle');

  const fields = [
    { key: 'investment_style', labelKey: 'profileStyle', icon: '🎯' },
    { key: 'investment_horizon', labelKey: 'profileHorizon', icon: '⏱' },
    { key: 'interest_sectors', labelKey: 'profileSectors', icon: '📊' },
    { key: 'risk_tolerance', labelKey: 'profileRisk', icon: '🛡' },
    { key: 'investment_amount', labelKey: 'profileAmount', icon: '💰' },
  ];

  fields.forEach(f => {
    const rawVal = answers[f.key];
    const labels = ANSWER_LABELS[f.key]?.[lang] || {};
    let displayVal = '';

    if (Array.isArray(rawVal)) {
      displayVal = rawVal.map(v => labels[v] || v).join(', ');
    } else {
      displayVal = labels[rawVal] || rawVal || '—';
    }

    const item = document.createElement('div');
    item.className = 'profile-item';
    item.innerHTML = `
      <span class="profile-icon">${f.icon}</span>
      <div class="profile-item-content">
        <span class="profile-label">${t(f.labelKey)}</span>
        <span class="profile-value">${displayVal}</span>
      </div>
    `;
    grid.appendChild(item);
  });
}

/* ---------- Results Rendering ---------- */
function renderResults() {
  if (!analysisResult) return;
  const lang = getLang();
  const r = analysisResult;

  // Header
  document.getElementById('headerBrand').innerHTML = t('brandName');
  document.getElementById('langToggleResults').textContent = t('langBtn');
  document.getElementById('restartBtn').textContent = t('restart');

  // Market summary
  document.getElementById('summaryTitle').textContent = t('analysisTitle');
  document.getElementById('summaryText').textContent =
    lang === 'ko' ? r.market_summary : r.market_summary_en;

  // Data transparency bar
  renderTransparencyBar(r);

  // User profile summary
  renderUserProfile();

  // Stock cards
  const grid = document.getElementById('stockGrid');
  grid.innerHTML = '';

  document.getElementById('recTitle').textContent = t('recommendationTitle');
  document.getElementById('recCount').textContent = r.recommendations.length;

  r.recommendations.forEach((stock, idx) => {
    grid.appendChild(createStockCard(stock, idx));
  });

  // Render news
  renderNews();

  // Disclaimer
  document.getElementById('disclaimerTitle').textContent = t('disclaimer');
  document.getElementById('disclaimerText').textContent =
    lang === 'ko' ? r.disclaimer : r.disclaimer_en;

  // Methodology section
  renderMethodology(r);
}

/* ---------- Upside/Downside Factor Rendering ---------- */
function _renderFactorSection(stock, lang) {
  if (!stock.upside_factors || !stock.downside_factors) return '';

  const upsideScore = stock.upside_score || 0;
  const downsideScore = stock.downside_score || 0;

  function renderFactorBar(factor) {
    const label = lang === 'ko' ? factor.label_ko : factor.label_en;
    const detail = lang === 'ko' ? factor.detail_ko : factor.detail_en;
    const activeClass = factor.active ? 'factor-active' : 'factor-inactive';
    return `
      <div class="factor-item ${activeClass}" title="${detail}">
        <div class="factor-header">
          <span class="factor-label">${label}</span>
          <span class="factor-score">${factor.score}</span>
        </div>
        <div class="factor-bar-bg">
          <div class="factor-bar-fill" style="width: ${factor.score}%"></div>
        </div>
        <div class="factor-detail">${detail}</div>
      </div>`;
  }

  const upsideHTML = stock.upside_factors.map(renderFactorBar).join('');
  const downsideHTML = stock.downside_factors.map(renderFactorBar).join('');

  const upsideCls = upsideScore >= 60 ? 'gauge-high' : upsideScore >= 40 ? 'gauge-mid' : 'gauge-low';
  const downsideCls = downsideScore >= 60 ? 'gauge-high' : downsideScore >= 40 ? 'gauge-mid' : 'gauge-low';

  return `
    <div class="factor-analysis-section">
      <div class="factor-summary">
        <div class="factor-gauge upside">
          <div class="gauge-label">${t('upsideScore')}</div>
          <div class="gauge-circle ${upsideCls}">
            <span class="gauge-value">${upsideScore}</span>
          </div>
        </div>
        <div class="factor-gauge downside">
          <div class="gauge-label">${t('downsideScore')}</div>
          <div class="gauge-circle ${downsideCls}">
            <span class="gauge-value">${downsideScore}</span>
          </div>
        </div>
      </div>
      <div class="factor-columns">
        <div class="factor-column upside-col">
          <h4 class="factor-col-title">${t('upsideTitle')}</h4>
          ${upsideHTML}
        </div>
        <div class="factor-column downside-col">
          <h4 class="factor-col-title">${t('downsideTitle')}</h4>
          ${downsideHTML}
        </div>
      </div>
    </div>`;
}

function createStockCard(stock, index) {
  const lang = getLang();
  const card = document.createElement('div');
  card.className = 'stock-card fade-in';
  card.style.animationDelay = `${index * 0.05}s`;

  const changeCls = stock.change_percent >= 0 ? 'positive' : 'negative';
  const changePrefix = stock.change_percent >= 0 ? '+' : '';
  const name = lang === 'ko' ? stock.name : stock.name_en;
  const sector = lang === 'ko' ? stock.sector : stock.sector_en;
  const reason = lang === 'ko' ? stock.recommendation_reason : stock.recommendation_reason_en;
  const risks = lang === 'ko' ? stock.risk_factors : stock.risk_factors_en;
  const catalysts = lang === 'ko' ? stock.growth_catalysts : stock.growth_catalysts_en;

  const canvasId = `chart-${index}`;

  // Score breakdown HTML
  const breakdownLabels = t('scoreLabels');
  let breakdownHTML = '';
  if (stock.score_breakdown) {
    Object.entries(stock.score_breakdown).forEach(([key, val]) => {
      const label = (typeof breakdownLabels === 'object' && breakdownLabels[key]) || key;
      breakdownHTML += `
        <div class="breakdown-item">
          <span class="breakdown-name">${label}</span>
          <div class="breakdown-bar-bg">
            <div class="breakdown-bar-fill" style="width: ${val}%"></div>
          </div>
          <span class="breakdown-value">${Math.round(val)}</span>
        </div>`;
    });
  }

  // Detail metrics — show clear message when data unavailable
  const naLabel = t('dataUnavailable');
  const metrics = [
    { label: 'PER', value: stock.per ? stock.per.toFixed(1) + 'x' : naLabel },
    { label: 'PBR', value: stock.pbr ? stock.pbr.toFixed(2) + 'x' : naLabel },
    { label: 'ROE', value: stock.roe ? stock.roe.toFixed(1) + '%' : naLabel },
    { label: lang === 'ko' ? '영업이익률' : 'Op. Margin', value: stock.operating_margin ? stock.operating_margin.toFixed(1) + '%' : naLabel },
    { label: lang === 'ko' ? '부채비율' : 'Debt Ratio', value: stock.debt_ratio ? stock.debt_ratio.toFixed(0) + '%' : naLabel },
    { label: lang === 'ko' ? '배당수익률' : 'Div. Yield', value: stock.dividend_yield ? stock.dividend_yield.toFixed(2) + '%' : naLabel },
  ];

  card.innerHTML = `
    <div class="stock-card-header">
      <div class="flex items-center">
        <div class="stock-rank">${index + 1}</div>
        <div class="stock-info">
          <div class="stock-name">${name}</div>
          <div class="stock-sector">${sector}</div>
        </div>
      </div>
      <div class="stock-price-area">
        <div class="stock-price">${stock.current_price ? '₩' + stock.current_price.toLocaleString() : 'N/A'}</div>
        <div class="stock-change ${changeCls}">${changePrefix}${stock.change_percent}%</div>
      </div>
    </div>
    <div class="score-section">
      <div class="score-bar-container">
        <span class="score-label">${t('score')}</span>
        <div class="score-bar-bg">
          <div class="score-bar-fill" style="width: ${stock.score}%"></div>
        </div>
        <span class="score-value">${stock.score}</span>
      </div>
    </div>
    <div class="stock-detail">
      <div class="detail-grid">
        ${metrics.map(m => `
          <div class="detail-item">
            <div class="label">${m.label}</div>
            <div class="value">${m.value}</div>
          </div>`).join('')}
      </div>
      <h4 style="font-size:0.8125rem;margin-bottom:8px;color:var(--text-secondary)">${t('breakdownTitle')}</h4>
      <div class="breakdown-grid">${breakdownHTML}</div>
      <div class="reason-box">
        <p><strong>${t('reasonTitle')}:</strong> ${reason}</p>
      </div>
      <div class="tags-row" style="margin-bottom:8px">
        ${risks.map(r => `<span class="tag risk">${r}</span>`).join('')}
      </div>
      <div class="tags-row">
        ${catalysts.map(c => `<span class="tag catalyst">${c}</span>`).join('')}
      </div>
      ${_renderFactorSection(stock, lang)}
      <div class="chart-container">
        <canvas id="${canvasId}"></canvas>
      </div>
      <div class="data-source-badge">
        ${t('dataSourceLabel')}: Yahoo Finance (yfinance)
      </div>
    </div>
  `;

  card.addEventListener('click', () => {
    const wasExpanded = card.classList.contains('expanded');
    card.classList.toggle('expanded');
    if (!wasExpanded && stock.price_history && stock.price_history.length > 0) {
      setTimeout(() => renderMiniChart(canvasId, stock.price_history), 100);
    }
  });

  return card;
}

async function renderNews() {
  const lang = getLang();
  try {
    const res = await fetch(`${API_BASE}/news?lang=${lang}`);
    const news = await res.json();
    const grid = document.getElementById('newsGrid');
    grid.innerHTML = '';

    document.getElementById('newsTitle').textContent = t('newsTitle');

    news.forEach(item => {
      const card = document.createElement('div');
      card.className = 'news-card fade-in';
      card.innerHTML = `
        <div class="news-category">${item.category}</div>
        <div class="news-title">${item.title}</div>
        <div class="news-summary">${item.summary}</div>
        <span class="sentiment-badge ${item.sentiment}">${item.sentiment === 'positive' ? (lang === 'ko' ? '긍정' : 'Positive') : (lang === 'ko' ? '중립' : 'Neutral')}</span>
      `;
      grid.appendChild(card);
    });
  } catch (e) {
    console.error('Failed to load news:', e);
  }
}

/* ---------- Transparency & Methodology ---------- */
function renderTransparencyBar(result) {
  const lang = getLang();
  let bar = document.getElementById('transparencyBar');
  if (!bar) {
    bar = document.createElement('div');
    bar.id = 'transparencyBar';
    bar.className = 'transparency-bar fade-in';
    const summary = document.querySelector('.market-summary');
    if (summary) summary.after(bar);
  }
  const sources = (result.data_sources || ['Yahoo Finance (yfinance)']).join(' · ');
  const version = result.engine_version || 'Orangic X v3.0';
  bar.innerHTML = `
    <span class="transparency-item">
      <span class="transparency-icon">📡</span>
      ${t('dataSourceLabel')}: ${sources}
    </span>
    <span class="transparency-item">
      <span class="transparency-icon">⚙️</span>
      ${t('engineVersionLabel')}: ${version}
    </span>
    <span class="transparency-item">
      <span class="transparency-icon">✅</span>
      ${t('noConflict')}
    </span>
  `;
}

function renderMethodology(result) {
  const lang = getLang();
  let section = document.getElementById('methodologySection');
  if (!section) {
    section = document.createElement('div');
    section.id = 'methodologySection';
    section.className = 'methodology-section fade-in';
    const disclaimer = document.querySelector('.disclaimer');
    if (disclaimer) disclaimer.before(section);
  }
  const text = lang === 'ko'
    ? (result.methodology || '')
    : (result.methodology_en || '');

  section.innerHTML = `
    <div class="methodology-header" onclick="this.parentNode.classList.toggle('open')">
      <h3>${t('methodologyTitle')}</h3>
      <span class="methodology-toggle-text">${t('methodologyToggle')}</span>
    </div>
    <div class="methodology-body">
      <p>${text}</p>
    </div>
  `;
}

/* ---------- Language Toggle ---------- */
function setupLangToggle() {
  // Landing page lang toggle
  const landingToggle = document.getElementById('langToggleLanding');
  if (landingToggle) {
    landingToggle.addEventListener('click', toggleLang);
  }
}

function toggleLang() {
  const newLang = getLang() === 'ko' ? 'en' : 'ko';
  setLang(newLang);

  // Update all lang toggles
  document.querySelectorAll('.lang-toggle').forEach(btn => {
    btn.textContent = t('langBtn');
  });

  if (document.getElementById('results').style.display === 'block') {
    renderResults();
  } else if (document.getElementById('landing').style.display === 'flex') {
    document.getElementById('brandName').innerHTML = t('brandName');
    document.getElementById('brandTagline').textContent = t('tagline');
    renderQuestion();
  }
}

/* ---------- Restart ---------- */
function restart() {
  currentStep = 0;
  answers = {};
  analysisResult = null;
  showLanding();
  renderQuestion();
}

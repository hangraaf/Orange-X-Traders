# Orangic X Engine Changelog

All modifications to the analysis engine are documented here with reasoning, per the **Data Integrity & Transparency** principle.

---

## v3.0 — 2026-05-11

### Added
- **20-Factor Upside/Downside Analysis**: 10 upside factors (실적 개선, 신규 수주, 기술 혁신, 정부 정책, M&A, 주주환원, 수급 개선, 환율 효과, 업황 회복, 기술적 돌파) and 10 downside factors (실적 악화, 자금조달 부담, 경영진 리스크, 규제, 재무 악화, 경쟁 심화, 원가 부담, 내부자 매도, 매크로, 공매도).
  - **Reasoning**: The "돈의 흐름" (money flow) principle — every factor answers whether money flows INTO (upside) or OUT OF (risk/dilution) the company.
- **Data Source Attribution**: All charts and financial indicators now display "Source: Yahoo Finance (yfinance)".
  - **Reasoning**: Data Integrity & Transparency principle — users must know where data comes from.
- **Algorithm Transparency Section**: Collapsible methodology explanation showing how scores are calculated.
  - **Reasoning**: UX Autonomy — users should understand the analysis basis, not receive opaque recommendations.
- **Improved Error Messaging**: "N/A" replaced with "데이터 제공 불가 (Yahoo Finance)" to clearly indicate data source limitations.
  - **Reasoning**: Error acknowledgment system — transparent about what we can and cannot provide.
- **Conflict of Interest Disclaimer**: Explicit statement that no brokerage or platform affiliations exist.
  - **Reasoning**: Ethical Monetization principle — no hidden financial relationships.

## v2.0 — 2026-05-10

### Changed
- **Strict Sector Filtering**: User-selected sectors are now pre-filtered at the router level before reaching the engine. Non-selected sector stocks are never included in recommendations.
  - **Reasoning**: Fix for sector contamination bug (e.g., 반도체 appearing in bio-only selection). Ensures Orangic X output integrity.
- **Stock DB Expansion**: 30 → 90 stocks across 8 sectors, classified per KRX standards.
  - **Reasoning**: Broader coverage with reliable sector classification from Korea Exchange.

## v1.0 — 2026-05-09

### Initial Release
- 10 Investment Commandments scoring framework (0-100 per commandment).
- 5 AI questions for user profiling (style, horizon, sectors, risk, amount).
- 30 Korean stocks with yfinance real-time data integration.
- Korean/English bilingual support.

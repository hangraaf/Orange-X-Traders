/* ==========================================================================
   Mini chart rendering with Canvas – clean, Rams-inspired
   ========================================================================== */

function renderMiniChart(canvasId, priceHistory) {
  const canvas = document.getElementById(canvasId);
  if (!canvas || !priceHistory || priceHistory.length < 2) return;

  const ctx = canvas.getContext('2d');
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.parentElement.getBoundingClientRect();

  canvas.width = rect.width * dpr;
  canvas.height = rect.height * dpr;
  canvas.style.width = rect.width + 'px';
  canvas.style.height = rect.height + 'px';
  ctx.scale(dpr, dpr);

  const w = rect.width;
  const h = rect.height;
  const padding = { top: 12, right: 12, bottom: 24, left: 50 };
  const chartW = w - padding.left - padding.right;
  const chartH = h - padding.top - padding.bottom;

  const prices = priceHistory.map(p => p.close);
  const minP = Math.min(...prices) * 0.998;
  const maxP = Math.max(...prices) * 1.002;
  const range = maxP - minP || 1;

  const toX = (i) => padding.left + (i / (prices.length - 1)) * chartW;
  const toY = (p) => padding.top + (1 - (p - minP) / range) * chartH;

  // Background
  ctx.fillStyle = '#faf8f5';
  ctx.fillRect(0, 0, w, h);

  // Grid lines
  ctx.strokeStyle = '#ece9e4';
  ctx.lineWidth = 0.5;
  const gridLines = 4;
  for (let i = 0; i <= gridLines; i++) {
    const y = padding.top + (chartH / gridLines) * i;
    ctx.beginPath();
    ctx.moveTo(padding.left, y);
    ctx.lineTo(w - padding.right, y);
    ctx.stroke();

    // Price labels
    const price = maxP - (range / gridLines) * i;
    ctx.fillStyle = '#9a9a9a';
    ctx.font = '10px -apple-system, sans-serif';
    ctx.textAlign = 'right';
    ctx.fillText(Math.round(price).toLocaleString(), padding.left - 6, y + 3);
  }

  // Date labels
  ctx.fillStyle = '#9a9a9a';
  ctx.font = '9px -apple-system, sans-serif';
  ctx.textAlign = 'center';
  const dateIndices = [0, Math.floor(prices.length / 2), prices.length - 1];
  dateIndices.forEach(i => {
    if (priceHistory[i]) {
      const date = priceHistory[i].date.substring(5); // MM-DD
      ctx.fillText(date, toX(i), h - 4);
    }
  });

  // Gradient fill
  const gradient = ctx.createLinearGradient(0, padding.top, 0, h - padding.bottom);
  gradient.addColorStop(0, 'rgba(212, 149, 106, 0.15)');
  gradient.addColorStop(1, 'rgba(212, 149, 106, 0.02)');

  ctx.beginPath();
  ctx.moveTo(toX(0), toY(prices[0]));
  for (let i = 1; i < prices.length; i++) {
    ctx.lineTo(toX(i), toY(prices[i]));
  }
  ctx.lineTo(toX(prices.length - 1), h - padding.bottom);
  ctx.lineTo(toX(0), h - padding.bottom);
  ctx.closePath();
  ctx.fillStyle = gradient;
  ctx.fill();

  // Line
  ctx.beginPath();
  ctx.moveTo(toX(0), toY(prices[0]));
  for (let i = 1; i < prices.length; i++) {
    ctx.lineTo(toX(i), toY(prices[i]));
  }
  ctx.strokeStyle = '#d4956a';
  ctx.lineWidth = 1.5;
  ctx.lineJoin = 'round';
  ctx.stroke();

  // End dot
  const lastX = toX(prices.length - 1);
  const lastY = toY(prices[prices.length - 1]);
  ctx.beginPath();
  ctx.arc(lastX, lastY, 3, 0, Math.PI * 2);
  ctx.fillStyle = '#d4956a';
  ctx.fill();
  ctx.beginPath();
  ctx.arc(lastX, lastY, 5, 0, Math.PI * 2);
  ctx.strokeStyle = 'rgba(212, 149, 106, 0.3)';
  ctx.lineWidth = 1;
  ctx.stroke();
}

'use strict';

const API_BASE = 'http://localhost:8000';
let currentJobId = null;
let pollInterval = null;
let stepTimer = null;

// Step simulation timings (ms) for demo feel
const STEP_TIMINGS = [0, 4000, 9000, 14000, 18000];

async function startPipeline() {
  const budget = parseFloat(document.getElementById('budget').value);
  const city = document.getElementById('city').value.trim();

  if (!budget || budget < 100) return showError('Please enter a valid budget.');
  if (!city) return showError('Please enter a city name.');

  // Reset UI
  resetUI();
  showStatus();
  setRunning(true);

  try {
    const res = await fetch(`${API_BASE}/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ budget, city }),
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }

    const job = await res.json();
    currentJobId = job.job_id;
    startStepAnimation();
    pollJob(currentJobId);
  } catch (e) {
    console.error(e);
    setRunning(false);
    setStatus(`❌ Failed to start: ${e.message}`, false);
  }
}

function startStepAnimation() {
  STEP_TIMINGS.forEach((ms, i) => {
    setTimeout(() => {
      if (i > 0) markStepDone(i);
      markStepActive(i + 1);
    }, ms);
  });
}

function markStepActive(n) {
  const el = document.getElementById(`step-${n}`);
  if (el) el.className = 'step active';
}
function markStepDone(n) {
  const el = document.getElementById(`step-${n}`);
  if (el) {
    el.className = 'step done';
    el.querySelector('.step-icon').textContent = '✅';
  }
}
function markAllDone() {
  for (let i = 1; i <= 5; i++) markStepDone(i);
}

function pollJob(jobId) {
  let attempts = 0;
  pollInterval = setInterval(async () => {
    attempts++;
    if (attempts > 180) { // 3 min timeout
      clearInterval(pollInterval);
      setRunning(false);
      setStatus('⏱️ Timeout — pipeline is taking too long', false);
      return;
    }
    try {
      const res = await fetch(`${API_BASE}/status/${jobId}`);
      const data = await res.json();

      if (data.status === 'completed') {
        clearInterval(pollInterval);
        markAllDone();
        setStatus('✅ Pipeline complete!', false);
        document.getElementById('spinner').style.display = 'none';
        setRunning(false);
        fetchAndRender(jobId);
      } else if (data.status === 'failed') {
        clearInterval(pollInterval);
        setRunning(false);
        setStatus(`❌ Pipeline failed: ${data.progress?.error || 'Unknown error'}`, false);
      }
    } catch (e) {
      console.warn('Poll error:', e);
    }
  }, 1000);
}

async function fetchAndRender(jobId) {
  try {
    const res = await fetch(`${API_BASE}/result/${jobId}`);
    const data = await res.json();
    renderResults(data);
  } catch (e) {
    console.error('Render error:', e);
  }
}

function renderResults(data) {
  const ev = data.event || {};
  const rs = document.getElementById('results');

  // Duration
  if (data.duration_seconds) {
    document.getElementById('resultsDuration').textContent =
      `⚡ Generated in ${data.duration_seconds.toFixed(1)}s by 5 autonomous AI agents`;
  }

  // Event Hero Card
  const badges = document.getElementById('eventBadges');
  badges.innerHTML = [
    ev.format?.toUpperCase(), ev.city, ev.date, `${ev.capacity} Seats`
  ].filter(Boolean).map(t => `<span class="pill">${t}</span>`).join('');

  document.getElementById('eventTitle').textContent = ev.title || 'Your AI Event';
  document.getElementById('eventSubtitle').textContent = ev.subtitle || ev.tagline || '';

  const meta = document.getElementById('eventMeta');
  meta.innerHTML = [
    { icon: '📅', label: 'Date', value: ev.date },
    { icon: '📍', label: 'City', value: ev.city },
    { icon: '⏱', label: 'Duration', value: `${ev.duration_days} Day(s)` },
    { icon: '👥', label: 'Capacity', value: `${ev.capacity} Ppl` },
    { icon: '💰', label: 'Budget', value: `$${Number(ev.budget).toLocaleString()}` },
  ].map(m => `
    <div class="meta-item">
      <div class="meta-icon">${m.icon}</div>
      <div class="meta-label">${m.label}</div>
      <div class="meta-value">${m.value || '—'}</div>
    </div>
  `).join('');

  // Trends
  const trendsList = document.getElementById('trendsList');
  let tData = data.trends || [];
  if (!Array.isArray(tData)) {
    tData = tData.trends || [tData];
  }
  trendsList.innerHTML = tData.slice(0, 5).map(t => `
    <div class="trend-item">
      <div class="trend-rank">#${t.rank}</div>
      <div class="trend-info">
        <h4>${t.topic}</h4>
        <p>${t.description || t.why_relevant || ''}</p>
      </div>
      <div class="trend-score">
        <div class="score-bar-wrap"><div class="score-bar" style="width:${t.trend_score || 80}%"></div></div>
        <div class="score-num">${t.trend_score || 80}</div>
      </div>
    </div>
  `).join('');

  // Event Details
  const details = document.getElementById('eventDetails');
  details.innerHTML = `
    <div style="display:flex;flex-direction:column;gap:12px;">
      <div>
        <div style="font-size:0.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Theme</div>
        <div style="font-weight:600;">${ev.theme || '—'}</div>
      </div>
      <div>
        <div style="font-size:0.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Audience</div>
        <div style="font-size:0.9rem;color:var(--muted);">${ev.target_audience || '—'}</div>
      </div>
      <div>
        <div style="font-size:0.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Key Topics</div>
        <div class="chip-list">${(ev.key_topics || []).map(t => `<span class="chip">${t}</span>`).join('')}</div>
      </div>
      <div>
        <div style="font-size:0.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Hashtags</div>
        <div style="font-size:0.85rem;color:var(--primary2);">${(ev.hashtags || []).join(' ')}</div>
      </div>
      <div>
        <div style="font-size:0.75rem;color:var(--muted);text-transform:uppercase;letter-spacing:0.8px;margin-bottom:4px;">Description</div>
        <div style="font-size:0.82rem;color:var(--muted);line-height:1.6;">${(ev.short_description || '').slice(0, 200)}...</div>
      </div>
    </div>
  `;

  // Agenda
  const agendaList = document.getElementById('agendaList');
  const agenda = data.agenda || [];
  const days = [...new Set(agenda.map(s => s.day))];
  agendaList.innerHTML = days.map(day => `
    <div class="agenda-day-label">Day ${day}</div>
    ${agenda.filter(s => s.day === day).map(s => `
      <div class="agenda-item">
        <div class="agenda-time">${s.time || ''}</div>
        <span class="agenda-type-badge type-${(s.type || 'other').toLowerCase().replace(/\s/g, '-')}">${s.type || ''}</span>
        <div class="agenda-content">
          <h4>${s.title}</h4>
          <p>${s.description || ''} ${s.speaker ? `· <em>${s.speaker}</em>` : ''}</p>
        </div>
      </div>
    `).join('')}
  `).join('');

  // Venues
  const venueList = document.getElementById('venueList');
  venueList.innerHTML = (data.venues || []).map((v, i) => `
    <div class="venue-card ${i === 0 ? 'top' : ''}">
      ${i === 0 ? '<div class="venue-top-label">⭐ Recommended</div>' : ''}
      <div class="venue-name">${v.name}</div>
      <div class="venue-addr">📍 ${v.address}</div>
      <div class="venue-stats">
        <div class="venue-stat"><strong>${v.capacity}</strong> <span>seats</span></div>
        <div class="venue-stat"><strong>$${v.cost_per_day_usd}</strong> <span>/day</span></div>
        <div class="venue-stat"><strong>${v.venue_type || ''}</strong></div>
      </div>
      <div class="chip-list">${(v.amenities || []).map(a => `<span class="chip">${a}</span>`).join('')}</div>
      <a href="${v.maps_url || '#'}" target="_blank" class="venue-link">🗺️ View on Maps →</a>
    </div>
  `).join('');

  // Budget
  const bb = data.budget_breakdown || {};
  const breakdown = bb.breakdown || {};
  const budgetEl = document.getElementById('budgetBreakdown');
  budgetEl.innerHTML = Object.entries(breakdown).map(([key, val]) => `
    <div class="budget-item">
      <span class="budget-label">${key.replace(/_/g, ' ')}</span>
      <div class="budget-bar-row">
        <div class="budget-bar-bg"><div class="budget-bar-fill" style="width:${val.percentage}%"></div></div>
      </div>
      <span class="budget-amount">$${Number(val.amount).toLocaleString(undefined, { maximumFractionDigits: 0 })}</span>
    </div>
  `).join('') + `
    <div class="budget-total-row">
      <span>Total allocated</span>
      <span class="surplus-badge ${bb.feasible ? 'ok' : 'over'}">
        ${bb.feasible ? '✅' : '⚠️'} Surplus $${Number(bb.surplus || 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}
      </span>
    </div>
  `;

  // Social
  const sm = data.social_media || {};
  document.getElementById('post-linkedin').textContent = sm.linkedin?.post || '';
  document.getElementById('post-twitter_x').textContent = sm.twitter_x?.post || '';
  const threadEl = document.getElementById('twitter-thread');
  threadEl.innerHTML = (sm.twitter_x?.thread || []).map(t => `
    <div class="post-box" style="opacity:0.7;font-size:0.85rem;">${t}</div>
  `).join('');
  document.getElementById('post-instagram').textContent = sm.instagram?.caption || '';

  // Email
  const ei = data.email_invite || {};
  document.getElementById('emailSubject').textContent = `📧 Subject: ${ei.subject || ''}`;
  const frame = document.getElementById('emailFrame');
  if (ei.html) {
    frame.srcdoc = ei.html;
  }

  // Invitations
  const inv = data.invitations || {};
  document.getElementById('inviteStats').innerHTML = `
    <div class="stat-chip"><div class="n" style="color:var(--success)">${inv.sent || 0}</div><div class="l">Sent</div></div>
    <div class="stat-chip"><div class="n">${inv.total || 0}</div><div class="l">Total</div></div>
    <div class="stat-chip"><div class="n" style="color:var(--warn)">${inv.failed || 0}</div><div class="l">Failed</div></div>
    <div class="stat-chip"><div class="n" style="color:var(--accent);font-size:0.9rem;text-transform:uppercase">${inv.mode || 'mock'}</div><div class="l">Mode</div></div>
  `;

  // Guest grid — use static list since result doesn't expose individual guests
  const guests = [
    { name: 'Ahmed Ben Ali', role: 'AI Engineer' },
    { name: 'Yasmine Khalil', role: 'ML Researcher' },
    { name: 'Omar Mansour', role: 'Startup Founder' },
    { name: 'Sara El-Amin', role: 'DevRel Engineer' },
    { name: 'Karim Tazi', role: 'Cloud Architect' },
    { name: 'Nour Ibrahim', role: 'Product Manager' },
    { name: 'Tarek Saleh', role: 'CTO / Co-founder' },
    { name: 'Ines Belhaj', role: 'Data Scientist' },
  ];
  document.getElementById('inviteGrid').innerHTML = guests.map(g => `
    <div class="invite-item">
      <div class="inv-name">${g.name}</div>
      <div class="inv-role">${g.role}</div>
      <div class="inv-status">✓ Invited</div>
    </div>
  `).join('');

  rs.classList.add('visible');
  rs.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ── UI helpers ────────────────────────────────────────────────────────────────
function showStatus() {
  document.getElementById('statusPanel').classList.add('visible');
}
function setRunning(running) {
  const btn = document.getElementById('runBtn');
  const txt = document.getElementById('btnText');
  btn.disabled = running;
  txt.textContent = running ? '⏳ Running Pipeline...' : '🚀 Launch Agent Pipeline';
}
function setStatus(msg, spinning = true) {
  document.getElementById('statusText').textContent = msg;
  const spinnerEl = document.getElementById('spinner');
  spinnerEl.style.display = spinning ? 'block' : 'none';
}
function resetUI() {
  clearInterval(pollInterval);
  document.getElementById('results').classList.remove('visible');
  document.getElementById('statusPanel').classList.remove('visible');
  for (let i = 1; i <= 5; i++) {
    const el = document.getElementById(`step-${i}`);
    if (el) { el.className = 'step'; el.querySelector('.step-icon').textContent = ['🔍', '🧩', '✍️', '📍', '📩'][i - 1]; }
  }
}
function showError(msg) {
  alert(`⚠️ ${msg}`);
}

function switchSocial(platform, btn) {
  document.querySelectorAll('.social-tab').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.social-content').forEach(c => c.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById(`social-${platform}`).classList.add('active');
}

function copyText(elementId) {
  const text = document.getElementById(elementId).textContent;
  navigator.clipboard.writeText(text).then(() => {
    const btn = event.target;
    btn.textContent = '✅ Copied!';
    setTimeout(() => btn.textContent = '📋 Copy Post', 2000);
  });
}

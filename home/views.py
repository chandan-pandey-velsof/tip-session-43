import json
import requests as http_requests
from django.conf import settings
from django.http import HttpResponse


def tip_api_proxy(request, path):
    """Server-side proxy: forwards browser requests to the TIP API, injecting the API key."""
    url = f"{settings.TIP_API_URL.rstrip('/')}/{path}"
    headers = {"x-api-key": settings.TIP_API_TOKEN}
    if request.META.get("CONTENT_TYPE"):
        headers["Content-Type"] = request.META["CONTENT_TYPE"]
    body = request.body if request.body else None
    try:
        resp = http_requests.request(
            method=request.method,
            url=url,
            headers=headers,
            data=body,
            params=request.GET,
            timeout=30,
        )
        return HttpResponse(
            resp.content,
            status=resp.status_code,
            content_type=resp.headers.get("Content-Type", "application/json"),
        )
    except Exception as exc:
        return HttpResponse(
            json.dumps({"status": False, "message": str(exc)}),
            status=502,
            content_type="application/json",
        )


def index(request):
    html = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Examiner Analysis — TriangleIP</title>
<link rel='stylesheet' href='/static/tip_design.css'>
<style>
  :root {
    --tip-primary: #4f46e5;
    --tip-text-secondary: #6b7280;
  }
  .search-wrap { position: relative; max-width: 480px; margin: 0 auto 2rem; }
  .search-wrap input {
    width: 100%; padding: 12px 16px; font-size: 15px; border: 2px solid #e5e7eb;
    border-radius: 8px; outline: none; font-family: inherit; box-sizing: border-box;
    transition: border-color .2s;
  }
  .search-wrap input:focus { border-color: var(--tip-primary); }
  .search-wrap label {
    display: block; margin-bottom: 6px; font-weight: 600; font-size: 14px;
    color: var(--tip-text-secondary);
  }
  .dropdown {
    position: absolute; top: 100%; left: 0; right: 0; background: #fff;
    border: 1px solid #e5e7eb; border-radius: 8px; max-height: 260px;
    overflow-y: auto; z-index: 100; box-shadow: 0 8px 24px rgba(0,0,0,.1);
    display: none;
  }
  .dropdown.open { display: block; }
  .dropdown-item {
    padding: 10px 16px; cursor: pointer; font-size: 14px; border-bottom: 1px solid #f3f4f6;
  }
  .dropdown-item:last-child { border-bottom: none; }
  .dropdown-item:hover { background: #f0f0ff; }
  .placeholder-msg {
    text-align: center; padding: 4rem 1rem; color: var(--tip-text-secondary);
    font-size: 16px;
  }
  .tip-stats-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin-bottom: 2rem; }
  @media (max-width: 768px) { .tip-stats-row { grid-template-columns: repeat(2, 1fr); } }
  .chart-container { margin-bottom: 2rem; }
  .bar-chart { display: flex; flex-direction: column; gap: 14px; }
  .bar-group { display: flex; flex-direction: column; gap: 4px; }
  .bar-label { font-size: 13px; font-weight: 600; color: var(--tip-text-secondary); }
  .bar-row { display: flex; align-items: center; gap: 10px; }
  .bar-track { flex: 1; height: 28px; background: #f3f4f6; border-radius: 6px; overflow: hidden; display: flex; }
  .bar-fill-allowed { height: 100%; background: var(--tip-primary); border-radius: 6px 0 0 6px; transition: width .4s; }
  .bar-fill-rejected { height: 100%; background: #f97316; border-radius: 0 6px 6px 0; transition: width .4s; }
  .bar-value { font-size: 13px; font-weight: 600; min-width: 36px; text-align: right; }
  .bar-legend { display: flex; gap: 20px; margin-bottom: 12px; }
  .bar-legend span { display: flex; align-items: center; gap: 6px; font-size: 13px; }
  .bar-legend .dot { width: 12px; height: 12px; border-radius: 3px; }
  .dot-allowed { background: var(--tip-primary); }
  .dot-rejected { background: #f97316; }
  .applicant-list { list-style: none; padding: 0; margin: 0; }
  .applicant-list li {
    display: flex; justify-content: space-between; align-items: center;
    padding: 12px 0; border-bottom: 1px solid #f3f4f6; font-size: 14px;
  }
  .applicant-list li:last-child { border-bottom: none; }
  .applicant-name { font-weight: 600; }
  .applicant-count { color: var(--tip-text-secondary); }
  .applicant-allowance { font-size: 13px; }
  .loading-spinner {
    text-align: center; padding: 3rem; color: var(--tip-text-secondary); font-size: 15px;
  }
  .error-card { border-left: 4px solid #ef4444; }
  .section-title { font-size: 16px; font-weight: 700; margin-bottom: 12px; }
  .diagnostics-table { font-size: 13px; }
  .diagnostics-table td { padding: 4px 8px; vertical-align: top; }
  .diagnostics-table td:first-child { font-weight: 600; white-space: nowrap; color: var(--tip-text-secondary); }
</style>
</head>
<body>
<div class='tip-page'>
  <h1 class='tip-page-title'>Examiner Analysis</h1>

  <!-- Search -->
  <div class="search-wrap">
    <label for="examiner-input">Search Examiner</label>
    <input type="text" id="examiner-input" placeholder="Type at least 2 characters…" autocomplete="off">
    <div class="dropdown" id="dropdown"></div>
  </div>

  <!-- Content area -->
  <div id="content">
    <div class="placeholder-msg">
      <p style="font-size:40px;margin-bottom:8px;">🔍</p>
      <p>Search for an examiner above to view their analysis dashboard.</p>
    </div>
  </div>

  <!-- Diagnostics -->
  <div class="tip-card" style="margin-top:2rem;">
    <details>
      <summary style="cursor:pointer;font-weight:600;">Diagnostics</summary>
      <div id="diagnostics" style="margin-top:12px;">
        <table class="tip-table diagnostics-table">
          <tr><td>Request</td><td>Examiner Analysis dashboard with live search, stat cards, bar chart, and top applicants list.</td></tr>
          <tr><td>API Calls</td><td id="diag-calls">None yet — no examiner selected.</td></tr>
          <tr><td>Input Parameters</td><td id="diag-inputs">—</td></tr>
          <tr><td>Output Parameters</td><td id="diag-outputs">—</td></tr>
          <tr><td>Field Mapping</td><td id="diag-mapping">—</td></tr>
        </table>
      </div>
    </details>
  </div>
</div>

<script>
(function() {
  const input = document.getElementById('examiner-input');
  const dropdown = document.getElementById('dropdown');
  const content = document.getElementById('content');
  let debounceTimer = null;

  // ── Suggest ──────────────────────────────────────────────
  input.addEventListener('input', function() {
    const q = input.value.trim();
    if (q.length < 2) { dropdown.classList.remove('open'); dropdown.innerHTML = ''; return; }
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(() => {
      fetch('/tip-api/v1/examiner/suggest?q=' + encodeURIComponent(q))
        .then(r => r.json())
        .then(json => {
          if (json.status && json.data && json.data.length) {
            dropdown.innerHTML = json.data.map(d =>
              '<div class="dropdown-item" data-name="' + d.id + '">' + d.text + '</div>'
            ).join('');
            dropdown.classList.add('open');
          } else {
            dropdown.innerHTML = '<div class="dropdown-item" style="color:var(--tip-text-secondary);">No results found</div>';
            dropdown.classList.add('open');
          }
        })
        .catch(() => {
          dropdown.innerHTML = '<div class="dropdown-item" style="color:#ef4444;">Error fetching suggestions</div>';
          dropdown.classList.add('open');
        });
    }, 250);
  });

  // ── Select examiner ──────────────────────────────────────
  dropdown.addEventListener('click', function(e) {
    const item = e.target.closest('.dropdown-item');
    if (!item || !item.dataset.name) return;
    const name = item.dataset.name;
    input.value = name;
    dropdown.classList.remove('open');
    loadExaminer(name);
  });

  // Close dropdown on outside click
  document.addEventListener('click', function(e) {
    if (!e.target.closest('.search-wrap')) dropdown.classList.remove('open');
  });

  // ── Load examiner data ───────────────────────────────────
  function loadExaminer(name) {
    content.innerHTML = '<div class="loading-spinner">Loading data for <strong>' + name + '</strong>…</div>';

    const endpoints = [
      { key: 'overview',   method: 'POST', url: '/tip-api/v1/examiner/overview',        body: { examiner_name: name } },
      { key: 'allowance',  method: 'POST', url: '/tip-api/v1/examiner/allowance-rate',  body: { examiner_name: name } },
      { key: 'topEntities',method: 'POST', url: '/tip-api/v1/examiner/top-entities',    body: { examiner_name: name } },
    ];

    const diagCalls = endpoints.map(e => e.method + ' ' + e.url).join('<br>');
    const diagInputs = JSON.stringify({ examiner_name: name });

    Promise.all(
      endpoints.map(ep =>
        fetch(ep.url, { method: ep.method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(ep.body) })
          .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
          .then(json => { if (!json.status) throw new Error(json.message || 'API error'); return { key: ep.key, data: json.data }; })
          .catch(err => ({ key: ep.key, error: err.message }))
      )
    ).then(results => {
      const map = {};
      results.forEach(r => map[r.key] = r);

      // Diagnostics — output params
      const diagOutputs = [];
      const diagMapping = [];
      if (map.overview && !map.overview.error) {
        const p = map.overview.data.ex_rule.profile;
        const oa = map.overview.data.ex_rule.oa;
        const pend = map.overview.data.ex_rule.pendency;
        diagOutputs.push('overview → profile.total=' + p.total + ', grant_rate_text=' + p.grant_rate_text + ', pendency.average=' + pend.average + ', oa.average_oa=' + oa.average_oa);
        diagMapping.push('data.ex_rule.profile.total → Total Applications card');
        diagMapping.push('data.ex_rule.profile.grant_rate_text → Grant Rate % card');
        diagMapping.push('data.ex_rule.pendency.average → Avg Pendency card');
        diagMapping.push('data.ex_rule.oa.average_oa → Avg Office Actions card');
      }
      if (map.allowance && !map.allowance.error) {
        const a = map.allowance.data.ex_rule.allowance;
        diagOutputs.push('allowance-rate → categories=' + JSON.stringify(a.allowance.categories) + ', series=' + JSON.stringify(a.allowance.series) + ', rej_series=' + JSON.stringify(a.allowance_rej.series));
        diagMapping.push('data.ex_rule.allowance.allowance.categories → Bar chart labels');
        diagMapping.push('data.ex_rule.allowance.allowance.series → Allowed bar values');
        diagMapping.push('data.ex_rule.allowance.allowance_rej.series → Rejected bar values');
      }
      if (map.topEntities && !map.topEntities.error) {
        const t = map.topEntities.data.ex_rule.attornies;
        diagOutputs.push('top-entities → attornee_names=' + JSON.stringify(t.attornee_names) + ', attornee_count=' + JSON.stringify(t.attornee_count) + ', allowances=' + JSON.stringify(t.allowances));
        diagMapping.push('data.ex_rule.attornies.attornee_names → Applicant list names');
        diagMapping.push('data.ex_rule.attornies.attornee_count → Applicant list counts');
        diagMapping.push('data.ex_rule.attornies.allowances → Applicant list allowance rates');
      }

      document.getElementById('diag-calls').innerHTML = diagCalls;
      document.getElementById('diag-inputs').textContent = diagInputs;
      document.getElementById('diag-outputs').innerHTML = diagOutputs.join('<br>') || '—';
      document.getElementById('diag-mapping').innerHTML = diagMapping.join('<br>') || '—';

      renderDashboard(name, map);
    });
  }

  // ── Render ───────────────────────────────────────────────
  function renderDashboard(name, map) {
    let html = '';

    // Errors
    Object.values(map).forEach(r => {
      if (r.error) {
        html += '<div class="tip-card error-card" style="margin-bottom:1rem;"><strong>Error (' + r.key + '):</strong> ' + r.error + '</div>';
      }
    });

    // ── Stat cards ──
    if (map.overview && !map.overview.error) {
      const p = map.overview.data.ex_rule.profile;
      const oa = map.overview.data.ex_rule.oa;
      const pend = map.overview.data.ex_rule.pendency;
      html += '<div class="tip-stats-row">';
      html += statCard('Total Applications', p.total);
      html += statCard('Grant Rate %', p.grant_rate_text + '%');
      html += statCard('Avg Pendency', pend.average);
      html += statCard('Avg Office Actions', oa.average_oa);
      html += '</div>';
    }

    // ── Bar chart ──
    if (map.allowance && !map.allowance.error) {
      const a = map.allowance.data.ex_rule.allowance;
      const cats = a.allowance.categories;
      const allowed = a.allowance.series;
      const rejected = a.allowance_rej.series;
      const maxVal = Math.max(...allowed, ...rejected, 1);

      html += '<div class="tip-card chart-container">';
      html += '<div class="section-title">Allowance Rate by Category</div>';
      html += '<div class="bar-legend"><span><span class="dot dot-allowed"></span> Allowed</span><span><span class="dot dot-rejected"></span> Rejected</span></div>';
      html += '<div class="bar-chart">';
      for (let i = 0; i < cats.length; i++) {
        const aw = (allowed[i] / maxVal * 100).toFixed(1);
        const rw = (rejected[i] / maxVal * 100).toFixed(1);
        html += '<div class="bar-group">';
        html += '<div class="bar-label">' + cats[i] + '</div>';
        html += '<div class="bar-row">';
        html += '<div class="bar-track">';
        html += '<div class="bar-fill-allowed" style="width:' + aw + '%"></div>';
        html += '<div class="bar-fill-rejected" style="width:' + rw + '%"></div>';
        html += '</div>';
        html += '<span class="bar-value" style="color:var(--tip-primary)">' + allowed[i] + '</span>';
        html += '<span class="bar-value" style="color:#f97316">' + rejected[i] + '</span>';
        html += '</div></div>';
      }
      html += '</div></div>';
    }

    // ── Top applicants ──
    if (map.topEntities && !map.topEntities.error) {
      const t = map.topEntities.data.ex_rule.attornies;
      html += '<div class="tip-card">';
      html += '<div class="section-title">Top Applicants</div>';
      html += '<ul class="applicant-list">';
      for (let i = 0; i < t.attornee_names.length; i++) {
        html += '<li>';
        html += '<span class="applicant-name">' + t.attornee_names[i] + '</span>';
        html += '<span>';
        html += '<span class="applicant-allowance" style="margin-right:16px;">' + t.allowances[i] + '% allowance</span>';
        html += '<span class="applicant-count">' + t.attornee_count[i] + ' applications</span>';
        html += '</span>';
        html += '</li>';
      }
      html += '</ul></div>';
    }

    if (!html) {
      html = '<div class="tip-card error-card">No data could be loaded for this examiner.</div>';
    }

    content.innerHTML = html;
  }

  function statCard(label, value) {
    return '<div class="tip-card"><div class="tip-card-value">' + value + '</div><div style="font-size:13px;color:var(--tip-text-secondary);margin-top:4px;">' + label + '</div></div>';
  }
})();
</script>
</body>
</html>"""
    return HttpResponse(html, content_type="text/html")

const endpoints = {
  latest: "/latest",
  estimate: "/estimate/latest",
  summary: "/stats/summary",
  readings: "/readings?limit=20",
  daily: "/stats/daily?limit_days=14",
};

function formatNum(value, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "--";
  }
  return Number(value).toFixed(digits);
}

function setText(id, value) {
  const el = document.getElementById(id);
  if (el) {
    el.textContent = value;
  }
}

function renderReadings(rows) {
  const body = document.getElementById("readings-body");
  if (!body) return;

  if (!rows || rows.length === 0) {
    body.innerHTML = '<tr><td colspan="7">No data yet</td></tr>';
    return;
  }

  body.innerHTML = rows
    .map((row) => {
      return `
        <tr>
          <td>${row.timestamp ?? "--"}</td>
          <td>${row.station_id ?? "--"}</td>
          <td>${formatNum(row.temperature_c)}</td>
          <td>${formatNum(row.humidity_pct)}</td>
          <td>${row.sound_raw ?? "--"}</td>
          <td>${formatNum(row.sound_db_est)}</td>
          <td>${row.is_rush_hour === 1 ? "Yes" : "No"}</td>
        </tr>
      `;
    })
    .join("");
}

function renderDaily(rows) {
  const body = document.getElementById("daily-body");
  if (!body) return;

  if (!rows || rows.length === 0) {
    body.innerHTML = '<tr><td colspan="5">No data yet</td></tr>';
    return;
  }

  body.innerHTML = rows
    .map((row) => {
      return `
        <tr>
          <td>${row.date ?? "--"}</td>
          <td>${row.row_count ?? 0}</td>
          <td>${formatNum(row.avg_temperature)}</td>
          <td>${formatNum(row.avg_humidity)}</td>
          <td>${formatNum(row.avg_sound_raw, 0)}</td>
        </tr>
      `;
    })
    .join("");
}

async function fetchJson(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Request failed: ${url}`);
  }
  return response.json();
}

function setCrowdClass(level) {
  const el = document.getElementById("crowd-level");
  if (!el) return;

  el.classList.remove("status-low", "status-medium", "status-high");
  if (level === "Low") el.classList.add("status-low");
  if (level === "Medium") el.classList.add("status-medium");
  if (level === "High") el.classList.add("status-high");
}

async function refreshDashboard() {
  try {
    const [latestResp, estimateResp, summaryResp, readingsResp, dailyResp] = await Promise.all([
      fetchJson(endpoints.latest),
      fetchJson(endpoints.estimate),
      fetchJson(endpoints.summary),
      fetchJson(endpoints.readings),
      fetchJson(endpoints.daily),
    ]);

    const latest = latestResp.data;
    const summary = summaryResp.data;

    if (latest) {
      setText("temperature", `${formatNum(latest.temperature_c)} C`);
      setText("humidity", `${formatNum(latest.humidity_pct)} %`);
      setText("sound-raw", String(latest.sound_raw ?? "--"));
      setText("sound-db", `~ ${formatNum(latest.sound_db_est)} dB`);
      setText("station-id", latest.station_id ?? "--");
      setText("device-id", latest.device_id ?? "--");
      setText("source-timestamp", latest.timestamp ?? "--");
      setText("rush-hour", latest.is_rush_hour === 1 ? "Yes" : "No");
      setText("firmware-version", latest.firmware_version ?? "--");
    }

    if (estimateResp.status === "ok") {
      setText("crowd-level", estimateResp.crowd_level ?? "--");
      setText("crowd-score", `Score: ${estimateResp.score ?? "--"}`);
      setCrowdClass(estimateResp.crowd_level);
    }

    if (summary) {
      setText("total-rows", String(summary.total_rows ?? "0"));
      setText("first-record", summary.first_timestamp ?? "--");
      setText("latest-record", summary.latest_timestamp ?? "--");
      setText("avg-temp", `${formatNum(summary.avg_temperature)} C`);
      setText("avg-humidity", `${formatNum(summary.avg_humidity)} %`);
      setText("avg-sound", formatNum(summary.avg_sound_raw, 0));
    }

    renderReadings(readingsResp.data);
    renderDaily(dailyResp.data);

    setText("last-refresh", `Last refresh: ${new Date().toLocaleString()}`);
  } catch (error) {
    setText("last-refresh", `Refresh failed: ${error.message}`);
  }
}

const refreshButton = document.getElementById("refresh-btn");
if (refreshButton) {
  refreshButton.addEventListener("click", refreshDashboard);
}

refreshDashboard();
setInterval(refreshDashboard, 30000);

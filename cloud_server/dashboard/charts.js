const chartCtx = document.getElementById("pestChart");
const statsMeta = document.getElementById("statsMeta");
const deviceList = document.getElementById("deviceList");
const alertPanel = document.getElementById("alertPanel");

let pestChart;

function renderChart(totals) {
  const labels = Object.keys(totals);
  const values = Object.values(totals);

  if (pestChart) {
    pestChart.destroy();
  }

  pestChart = new Chart(chartCtx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Pest Count",
          data: values,
          borderRadius: 10,
          backgroundColor: "rgba(99, 102, 241, 0.72)",
          borderColor: "rgba(79, 70, 229, 0.98)",
          borderWidth: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: {
        duration: 650,
        easing: "easeOutQuart",
      },
      plugins: {
        legend: {
          labels: {
            color: "#334155",
            font: {
              weight: "600",
            },
          },
        },
      },
      scales: {
        x: {
          ticks: {
            color: "#334155",
          },
          grid: {
            color: "rgba(148, 163, 184, 0.18)",
          },
        },
        y: {
          beginAtZero: true,
          ticks: {
            color: "#334155",
          },
          grid: {
            color: "rgba(148, 163, 184, 0.18)",
          },
        },
      },
    },
  });
}

function renderDevices(devices) {
  deviceList.innerHTML = "";
  if (!devices.length) {
    deviceList.innerHTML = "<li>No devices found</li>";
    return;
  }
  devices.forEach((d) => {
    const badgeClass = d.status === "ONLINE" ? "online" : "offline";
    const warning = d.status === "OFFLINE" ? "<span class='warning'>Device offline</span>" : "";
    const li = document.createElement("li");
    li.classList.add("pulse");
    li.innerHTML = `
      <div class="row-main">
        <strong>${d.device_id}</strong>
        <span class="badge ${badgeClass}">${d.status}</span>
      </div>
      <div class="device-meta">Location: ${d.location || "N/A"}</div>
      <div class="device-meta">Last seen: ${new Date(d.last_seen).toLocaleString()}</div>
      <div class="device-meta">${warning}</div>
    `;
    deviceList.appendChild(li);
  });
}

function renderAlerts(alerts) {
  alertPanel.innerHTML = "";
  if (!alerts.length) {
    alertPanel.innerHTML = "<li>No alerts yet</li>";
    return;
  }
  alerts.forEach((a) => {
    const li = document.createElement("li");
    li.classList.add("pulse");
    li.innerHTML = `
      <div class="row-main">
        <span class="alert-title">${a.device_id}</span>
        <span class="badge offline">${a.pest_type.toUpperCase()}</span>
      </div>
      <div class="alert-meta">Count: ${a.count} / Threshold: ${a.threshold}</div>
      <div class="alert-meta">${a.message}</div>
      <div class="alert-meta">${new Date(a.timestamp).toLocaleString()}</div>
    `;
    alertPanel.appendChild(li);
  });
}

function renderStatsMeta(stats) {
  statsMeta.innerHTML = `
    <div class="stat-card">
      <div class="k">Records</div>
      <div class="v">${stats.records_considered ?? 0}</div>
    </div>
    <div class="stat-card">
      <div class="k">Realtime</div>
      <div class="v">${stats.realtime_points ?? 0}</div>
    </div>
    <div class="stat-card">
      <div class="k">Synced</div>
      <div class="v">${stats.synced_points ?? 0}</div>
    </div>
  `;
}

async function fetchData() {
  const [statsRes, devicesRes, alertsRes] = await Promise.all([
    fetch("/pest-stats"),
    fetch("/devices"),
    fetch("/alerts"),
  ]);

  const stats = await statsRes.json();
  const devices = await devicesRes.json();
  const alerts = await alertsRes.json();

  renderChart(stats.totals || {});
  renderDevices(devices || []);
  renderAlerts(alerts || []);
  renderStatsMeta(stats);
}

fetchData();
setInterval(fetchData, 5000);

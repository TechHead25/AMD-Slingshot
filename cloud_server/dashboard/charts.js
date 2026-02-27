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
          borderWidth: 1,
        },
      ],
    },
    options: {
      responsive: true,
      scales: {
        y: {
          beginAtZero: true,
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
    const warning =
      d.status === "OFFLINE" ? "<span class='warning'>Device offline</span>" : "";
    const li = document.createElement("li");
    li.innerHTML = `
      <strong>${d.device_id}</strong>
      <span class="badge ${badgeClass}">${d.status}</span>
      <div>Location: ${d.location || "N/A"}</div>
      <div>Last seen: ${new Date(d.last_seen).toLocaleString()}</div>
      <div>${warning}</div>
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
    li.innerHTML = `
      <strong>${a.device_id}</strong> | ${a.pest_type} (${a.count}/${a.threshold})
      <div>${a.message}</div>
      <small>${new Date(a.timestamp).toLocaleString()}</small>
    `;
    alertPanel.appendChild(li);
  });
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

  statsMeta.innerHTML = `
    <p>Records considered: ${stats.records_considered ?? 0}</p>
    <p>Realtime points: ${stats.realtime_points ?? 0} | Synced points: ${stats.synced_points ?? 0}</p>
  `;
}

fetchData();
setInterval(fetchData, 5000);

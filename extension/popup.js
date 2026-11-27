const input = document.getElementById("handle");
const output = document.getElementById("output");

function addLine(text, url) {
  const line = document.createElement("div");
  if (url) {
    const link = document.createElement("a");
    link.href = url;
    link.target = "_blank";
    link.textContent = text;
    line.appendChild(link);
  } else {
    line.textContent = text;
  }
  output.appendChild(line);
}
function addChart(title, labels, values, colors) {
  addLine(title);
  const canvas = document.createElement("canvas");
  output.appendChild(canvas);
  new Chart(canvas, {                              // Chart.js library
    type: "bar",
    data: { labels, datasets: [{ data: values, backgroundColor: colors }] },
    options: {
      animation: false,
      plugins: { legend: { display: false } },
       scales: {
        x: { ticks: { autoSkip: false, maxRotation: 90, minRotation: 90, font: { size: 9 } } },
        y: { beginAtZero: true, ticks: { precision: 0 } }
       }
    }
  });
}

chrome.storage.local.get("handle", (saved) => { input.value = saved.handle || ""; });

document.getElementById("go").addEventListener("click", async () => {
  const handle = input.value.trim();
  chrome.storage.local.set({ handle });
  output.textContent = "Loading...";

  try {
    const res = await fetch(`http://127.0.0.1:8000/recommend/${encodeURIComponent(handle)}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail);

    output.textContent = "";
    addLine(`Rating: ${data.rating}, Solved: ${data.solved}`);
    addLine("Weak topics: " + data.weak_topics.map(t => t.tag).join(", "));
    addLine("Strong topics: " + data.strong_topics.map(t => t.tag).join(", "));

    addLine("Recommended problems:");
    for (const p of data.recommendations) {
      addLine(`${p.name} (${p.rating})`, p.url);
    }

        const ratings = Object.keys(data.solved_by_rating);
    addChart("Problems by rating", ratings, Object.values(data.solved_by_rating),
      ratings.map(r => r < 1200 ? "#ccc" : r < 1400 ? "#7f7" : r < 1600 ? "#77ddbb" : "#aaf"));

    const days = [], counts = [];
    for (let i = 29; i >= 0; i--) {                // last 30 days, Indian time
      const d = new Date(Date.now() + 5.5 * 3600000 - i * 86400000).toISOString().slice(0, 10);
      days.push(d.slice(5));
      counts.push(data.solved_by_day[d] || 0);     // 0 if nothing solved
    }
    addChart("Solved per day (last 30 days)", days, counts, "#4a90d9");
  } catch (e) {
    output.textContent = "Error: " + e.message;
  }
});
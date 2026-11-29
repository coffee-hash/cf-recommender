(() => {
  const handle = location.pathname.split("/")[2];
  const page = document.querySelector("#pageContent");
  if (!handle || !page) return;

 
  function el(tag, text, parent) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    parent.appendChild(node);
    return node;
  }

  const box = document.createElement("div");
  box.className = "roundbox";              
  box.style.cssText = "padding:1em;margin-top:1em;background:#fff";

 
  const activity = document.querySelector(".userActivityRoundBox");
  if (activity) activity.after(box);
  else page.appendChild(box);

  function takePieChartPlace() {
    const title = [...page.querySelectorAll("h1,h2,h3,h4,h5,h6,div,span")]
      .find((n) => n.textContent.trim() === "Tags Solved");
    const pie = title && (title.closest(".roundbox") || title.parentElement);
    if (!pie || pie === page) return false;
    pie.before(box);
    pie.style.display = "none";
    return true;
  }
  if (!takePieChartPlace()) {
    const watcher = new MutationObserver(() => {
      if (takePieChartPlace()) watcher.disconnect();
    });
    watcher.observe(page, { childList: true, subtree: true });
  }

  el("h4", "Recommended problems", box);
  const status = el("div", "Loading...", box);

  chrome.runtime.sendMessage({ handle }, (reply) => {
    if (!reply || reply.error) {
      status.textContent = "Error: " + (reply ? reply.error : "no reply") + " (is the backend running?)";
      return;
    }
    const data = reply.data;
    status.textContent = "Weak topics: " + data.weak_topics.map((t) => t.tag).join(", ");

    const table = el("table", "", box);
    table.style.cssText = "width:100%;margin:0.8em 0;border-collapse:collapse";
    const head = el("tr", "", table);
    ["Problem", "Rating", "First-try chance"].forEach((h) => (el("th", h, head).style.textAlign = "left"));

    for (const p of data.recommendations) {
      const row = el("tr", "", table);
      const link = el("a", p.name, el("td", "", row));
      link.href = p.url;
      link.target = "_blank";
      el("td", String(p.rating), row);
      el("td", Math.round(p.probability * 100) + "%", row);
    }

    el("h4", "Problems solved by rating", box);
    const ratings = Object.keys(data.solved_by_rating);   
    new Chart(el("canvas", "", box), {                   
      type: "bar",
      data: {
        labels: ratings,
        datasets: [{
          data: Object.values(data.solved_by_rating),    
          backgroundColor: ratings.map((r) =>
            r < 1200 ? "#ccc" : r < 1400 ? "#7f7" : r < 1600 ? "#77ddbb" : "#aaf")
        }]
      },
      options: {
        animation: false,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true, ticks: { precision: 0 } } }
      }
    });

    el("h4", "Daily progress (last 30 days)", box);
    const days = [], counts = [];
    for (let i = 29; i >= 0; i--) {        
      const d = new Date(Date.now() + 5.5 * 3600000 - i * 86400000).toISOString().slice(0, 10);
      days.push(d.slice(5));
      counts.push(data.solved_by_day[d] || 0);
    }
    new Chart(el("canvas", "", box), {      
      type: "bar",
      data: { labels: days, datasets: [{ data: counts, backgroundColor: "#4a90d9" }] },
      options: {
        animation: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { autoSkip: false, maxRotation: 90, minRotation: 90, font: { size: 9 } } },
          y: { beginAtZero: true, ticks: { precision: 0 } }
        }
      }
    });
  });
})();
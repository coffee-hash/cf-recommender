chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  fetch(`http://127.0.0.1:8000/recommend/${encodeURIComponent(message.handle)}`)
    .then(async (res) => {
      const data = await res.json();
      sendResponse(res.ok ? { data } : { error: data.detail });
    })
    .catch((e) => sendResponse({ error: e.message }));
  return true; 
});

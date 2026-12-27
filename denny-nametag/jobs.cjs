// Use UTC like the upstream crontab. Keep the bearer out of argv and logs.
const last = new Map();
async function tick() {
  const now = new Date();
  const hour = now.getUTCHours();
  const day = now.toISOString().slice(0, 13);
  if (now.getUTCMinutes() !== 0) return;
  for (const [job, hours] of Object.entries({
    'send-reminders': [8], 'purge-deleted': [3], 'carddav-sync': [2, 10, 18]
  })) {
    if (!hours.includes(hour) || last.get(job) === day) continue;
    last.set(job, day);
    try {
      const response = await fetch(`http://web:3000/api/cron/${job}`, {
        headers: { Authorization: `Bearer ${process.env.CRON_SECRET}` },
        redirect: 'error', signal: AbortSignal.timeout(600000)
      });
      await response.body?.cancel();
      console.log(job, response.status);
    } catch { console.error(job, 'request failed'); }
  }
}
setInterval(tick, 30000);
tick();

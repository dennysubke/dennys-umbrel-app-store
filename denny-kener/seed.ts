// Local-only first check; never contact the upstream demo service.
export default [{
  tag: "kener", name: "Status server", description: "Kener HTTP health check",
  image: "/logo96.png", cron: "* * * * *", default_status: "UP", status: "ACTIVE",
  category_name: "Home", monitor_type: "API", down_trigger: null, degraded_trigger: null,
  type_data: JSON.stringify({url: "http://127.0.0.1:3000/healthcheck", method: "GET", headers: [],
    body: "", timeout: 10000, allowSelfSignedCert: false,
    eval: "(async function (code, ms) { return {status: code === 200 ? 'UP' : 'DOWN', latency: ms}; })"}),
  day_degraded_minimum_count: 1, day_down_minimum_count: 1,
  include_degraded_in_downtime: "NO", is_hidden: "NO",
  monitor_settings_json: JSON.stringify({uptime_formula_numerator: "up + maintenance",
    uptime_formula_denominator: "up + maintenance + down + degraded"})
}];

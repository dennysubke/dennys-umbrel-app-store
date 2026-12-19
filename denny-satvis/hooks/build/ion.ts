// A Cesium ion client token is public. Read it at startup so changing it never
// needs a rebuild. A missing setting or offline launch still uses Natural Earth.
export const ionAccessToken = await fetch("/api/ion.txt", {cache: "no-store", signal: AbortSignal.timeout(3000)})
  .then(async response => {
    const value = response.ok ? (await response.text()).trim() : "";
    return /^[A-Za-z0-9._-]{1,2048}$/.test(value) ? value : "";
  })
  .catch(() => "");

// Run only on the disposable test host. Replay two CelesTrak responses
// using Satvis fixtures at efa82804. Never spend the runner IP's daily quota.
const fixtures = {
  "weather": [
    {
      "OBJECT_NAME": "DMSP 5D-3 F16 (USA 172)",
      "OBJECT_ID": "2003-048A",
      "EPOCH": "2026-10-05T14:15:55.243296",
      "MEAN_MOTION": 14.14493349,
      "ECCENTRICITY": 0.00069188,
      "INCLINATION": 98.9842,
      "RA_OF_ASC_NODE": 303.1292,
      "ARG_OF_PERICENTER": 186.0795,
      "MEAN_ANOMALY": 287.9209,
      "EPHEMERIS_TYPE": 0,
      "CLASSIFICATION_TYPE": "U",
      "NORAD_CAT_ID": 28054,
      "ELEMENT_SET_NO": 999,
      "REV_AT_EPOCH": 18509,
      "BSTAR": 3.2083116e-05,
      "MEAN_MOTION_DOT": 1.6e-07,
      "MEAN_MOTION_DDOT": 0
    }
  ],
  "stations": [
    {
      "OBJECT_NAME": "ISS (ZARYA)",
      "OBJECT_ID": "1998-067A",
      "EPOCH": "2026-10-05T11:57:27.650880",
      "MEAN_MOTION": 15.48742155,
      "ECCENTRICITY": 0.00068774,
      "INCLINATION": 51.6314,
      "RA_OF_ASC_NODE": 114.1795,
      "ARG_OF_PERICENTER": 225.7345,
      "MEAN_ANOMALY": 134.3079,
      "EPHEMERIS_TYPE": 0,
      "CLASSIFICATION_TYPE": "U",
      "NORAD_CAT_ID": 25544,
      "ELEMENT_SET_NO": 999,
      "REV_AT_EPOCH": 58885,
      "BSTAR": 0.00010195541,
      "MEAN_MOTION_DOT": 5.123e-05,
      "MEAN_MOTION_DDOT": 0
    }
  ]
};
globalThis.fetch = async (input) => {
  const url = new URL(input);
  const records = url.hostname === "celestrak.org" && fixtures[url.searchParams.get("GROUP")];
  return records ? Response.json(records) : new Response("Offline in CI", {status: 503});
};

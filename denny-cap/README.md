# Cap on Umbrel

A self-hosted CAPTCHA server with site keys and traffic rules

Open Cap through Umbrel and enter the generated app password as the admin key. Create a site key and restrict it to your domains. Keep its secret on your backend only.

The dashboard stays behind Umbrel login. A separate listener on host loopback (127.0.0.1:16811) serves only the challenge, redeem and siteverify endpoints under /<site-key>/. For a website, route these paths through your own trusted HTTPS reverse proxy on the host. Never expose the dashboard. Use the public proxy URL in the widget, not the dashboard URL. Verify tokens on the server. Account protection and shared dashboard links are not exposed.

Requests share a rate limit by default. Only configure a visitor IP header if your proxy overwrites it with the real address. Back up the data directories together while stopped.

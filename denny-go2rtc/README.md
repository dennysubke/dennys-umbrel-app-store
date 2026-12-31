# go2rtc on Umbrel

A camera gateway for watching network streams in your browser

## Watch a camera

Open the app through Umbrel. Choose **add → Temporary stream**, enter a short name and a trusted camera URL such as `http://camera.example:8080/stream`, replacing the example with your own reachable MJPEG source. Select **add**, return to the stream list and open **stream**. Select MJPEG for a JPEG feed. For permanent entries use **config** and save a `streams` mapping, then restart the app. The upstream editor loads Monaco from an external CDN. Alternatively edit `data/config/go2rtc.yaml` while stopped:

```yaml
streams:
  Harbour: http://camera.example:8080/stream
```

## Limits and privacy

Only trusted administrators should have access. All authenticated users can change settings and see camera URLs. Use a private network and dedicated read-only camera accounts. Never share links containing credentials, expose the management API or enable public forwarding. Some source and playback controls remain visible but are unavailable. This package enables HTTP and RTSP input, MJPEG, MP4, HLS and WebSockets. No WebRTC listener, RTSP output port, hardware devices, local program execution or transcoding is configured. Browser support depends on the camera codec.

Stop the app before copying or restoring `data/config`. Encrypt backups because camera URLs may include credentials. Restore with owner 1000:1000, restart and check the stream list. This gateway does not archive recordings.

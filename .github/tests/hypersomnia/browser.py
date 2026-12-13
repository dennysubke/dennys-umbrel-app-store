#!/usr/bin/env python3
"""Exercise the local WASM game and two simultaneous native-server WebRTC sessions.

Usage: python browser.py https://umbrel-test:8977 --output artifacts
The normal test requires the live masterserver and game server. --menu-only is
an explicitly limited rendering diagnostic; it does not pass the integration.
"""

import argparse
import base64
from collections import deque
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright


# Keep normal CSS layout but render fewer WebGL pixels with CPU-only SwiftShader.
CI_VIEWPORT = {"width": 960, "height": 600}
CI_PIXEL_RATIO = 0.5
SIGNALLING_DELAY_SECONDS = 8.0


OBSERVER = r"""(() => {
  const state = window.__hypersomniaTest = {
    peers: [], channels: [], drawCalls: 0, logs: [], initialSnapshot: false,
    clientIdReceived: false, runtimeErrors: []
  };
  const bytes = value => typeof value === 'string'
    ? new TextEncoder().encode(value).length : (value?.byteLength ?? value?.size ?? 0);
  for (const kind of ['log', 'info', 'warn', 'error']) {
    const original = console[kind];
    console[kind] = function(...args) {
      const text = args.map(x => String(x)).join(' ');
      if (text.includes('Received initial state from the server at step:')) state.initialSnapshot = true;
      if (text.includes('Received client id:')) state.clientIdReceived = true;
      state.logs.push({kind, text});
      if (state.logs.length > 700) state.logs.shift();
      return Reflect.apply(original, this, args);
    };
  }
  addEventListener('error', event => state.runtimeErrors.push(String(event.message)));
  addEventListener('unhandledrejection', event => state.runtimeErrors.push(String(event.reason)));
  for (const type of ['WebGLRenderingContext', 'WebGL2RenderingContext']) {
    const prototype = window[type]?.prototype;
    if (!prototype) continue;
    for (const method of ['drawArrays', 'drawElements', 'drawArraysInstanced', 'drawElementsInstanced']) {
      const original = prototype[method];
      if (!original) continue;
      prototype[method] = function(...args) {
        state.drawCalls++;
        return Reflect.apply(original, this, args);
      };
    }
  }
  const watched = new WeakSet();
  function watchChannel(channel) {
    if (watched.has(channel)) return;
    watched.add(channel);
    const item = {label: channel.label, readyState: channel.readyState,
      sentMessages: 0, receivedMessages: 0, sentBytes: 0, receivedBytes: 0};
    state.channels.push(item);
    for (const name of ['open', 'close', 'error']) {
      channel.addEventListener(name, () => { item.readyState = channel.readyState; });
    }
    channel.addEventListener('message', event => {
      item.receivedMessages++;
      item.receivedBytes += bytes(event.data);
    });
    const send = channel.send;
    channel.send = function(value) {
      const result = Reflect.apply(send, this, [value]);
      item.sentMessages++;
      item.sentBytes += bytes(value);
      return result;
    };
  }
  const NativePeer = window.RTCPeerConnection;
  if (NativePeer) {
    window.RTCPeerConnection = class extends NativePeer {
      constructor(...args) {
        super(...args);
        const peer = this;
        const item = {connectionState: peer.connectionState,
          iceConnectionState: peer.iceConnectionState,
          iceServers: args[0]?.iceServers || [], transitions: [], stats: []};
        state.peers.push(item);
        const record = () => {
          item.connectionState = peer.connectionState;
          item.iceConnectionState = peer.iceConnectionState;
          item.transitions.push({connection: item.connectionState, ice: item.iceConnectionState});
        };
        peer.addEventListener('connectionstatechange', record);
        peer.addEventListener('iceconnectionstatechange', record);
        peer.addEventListener('datachannel', event => watchChannel(event.channel));
        const create = peer.createDataChannel;
        peer.createDataChannel = function(...parameters) {
          const channel = Reflect.apply(create, this, parameters);
          watchChannel(channel);
          return channel;
        };
        item.collect = async () => {
          const stats = await peer.getStats();
          const all = Array.from(stats.values());
          item.stats = all.filter(s =>
            s.type === 'data-channel' || s.type === 'transport' ||
            (s.type === 'candidate-pair' && s.state === 'succeeded'));
          const selectedIds = all.filter(s => s.type === 'transport')
            .map(s => s.selectedCandidatePairId).filter(Boolean);
          const selectedPairs = all.filter(s => s.type === 'candidate-pair' &&
            (selectedIds.includes(s.id) || s.selected));
          item.selectedRemoteCandidates = selectedPairs.map(pair => ({
            pairId: pair.id, bytesReceived: pair.bytesReceived, bytesSent: pair.bytesSent,
            candidate: all.find(s => s.id === pair.remoteCandidateId)
          }));
        };
      }
    };
  }
})();"""


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", help="Origin serving the actual app, masterserver proxy and WASM files")
    parser.add_argument("--output", type=Path, default=Path(os.environ.get("RUNNER_TEMP", ".")) / "hypersomnia-browser")
    parser.add_argument("--chromium", default=os.environ.get("CHROMIUM_EXECUTABLE"))
    parser.add_argument("--certificate", type=Path, help="Trust only this test endpoint certificate's public key")
    parser.add_argument("--timeout", type=int, default=240, help="Maximum seconds for each startup/join phase")
    parser.add_argument("--nickname", default="UmbrelCI")
    parser.add_argument("--expected-server-ip", help="Require the selected ICE candidate to be the published LAN host")
    parser.add_argument("--expected-udp-port", type=int, default=27016)
    parser.add_argument("--menu-only", action="store_true", help="Rendering diagnostic only; does not test networking")
    return parser.parse_args()


def read_state(page):
    return page.evaluate("""async () => {
      const s = window.__hypersomniaTest;
      if (!s) return {};
      await Promise.all(s.peers.map(p => p.collect().catch(() => {})));
      return JSON.parse(JSON.stringify(s));
    }""")


def game_is_rendering(page, timeout):
    page.wait_for_function("""() => window.Module?.calledRun &&
      window.__hypersomniaTest?.drawCalls > 100 &&
      document.querySelector('#canvas')?.width > 0 &&
      !document.querySelector('#progress-container')""", timeout=timeout)
    assert page.evaluate("isSecureContext && crossOriginIsolated"), "The game lacks a secure, cross-origin-isolated context"


def wait_for_game_connection(page, timeout):
    game_is_rendering(page, timeout)
    page.wait_for_function("""() => {
      const s = window.__hypersomniaTest;
      return s.initialSnapshot && s.clientIdReceived &&
        s.peers.some(p => p.connectionState === 'connected') &&
        s.channels.some(c => c.readyState === 'open' && c.sentMessages > 5 && c.receivedMessages > 5);
    }""", timeout=timeout)


class SignallingDelay:
    """Delay real server messages without changing their contents or order."""

    def __init__(self, evidence):
        self.evidence = evidence
        self.pending = deque()
        self.page_route = None
        self.first_message_at = None
        self.holding = True

    def route(self, websocket):
        assert self.page_route is None, "The delayed client unexpectedly opened another signalling connection"
        self.page_route = websocket
        self.evidence["url"] = websocket.url
        server = websocket.connect_to_server()
        # Only server -> page messages are intercepted. Client -> server traffic
        # and socket closure keep Playwright's default real-server forwarding.
        server.on_message(self.receive)

    def receive(self, message):
        if self.holding:
            if self.first_message_at is None:
                self.first_message_at = time.monotonic()
            self.pending.append(message)
            self.evidence["buffered_messages"] += 1
        else:
            self.page_route.send(message)

    def release(self, page, timeout_seconds):
        deadline = time.monotonic() + timeout_seconds
        while self.first_message_at is None:
            assert time.monotonic() < deadline, "No real server signalling message reached the delayed client"
            page.wait_for_timeout(100)
        release_at = self.first_message_at + SIGNALLING_DELAY_SECONDS
        while time.monotonic() < release_at:
            # Pump browser events while real time passes; do not mock game time
            # or wait for RTC readiness, which needs the buffered messages.
            page.wait_for_timeout(100)
        self.evidence["measured_delay_seconds"] = time.monotonic() - self.first_message_at
        assert self.evidence["measured_delay_seconds"] >= SIGNALLING_DELAY_SECONDS
        assert self.evidence["buffered_messages"] > 0
        # Keep holding during the drain so any newly received messages append
        # behind earlier messages instead of overtaking them.
        while self.pending:
            self.page_route.send(self.pending.popleft())
            self.evidence["released_messages"] += 1
        self.holding = False
        assert self.evidence["released_messages"] == self.evidence["buffered_messages"]


def focus_game_canvas(page):
    page.bring_to_front()
    canvas = page.locator("#canvas")
    bounds = canvas.bounding_box()
    assert bounds and bounds["width"] > 0 and bounds["height"] > 0, "The game canvas is not visible"
    canvas.click(position={"x": bounds["width"] * 0.5, "y": bounds["height"] * 0.5})
    return bounds


def exercise_game_input(page):
    bounds = focus_game_canvas(page)
    page.keyboard.down("w")
    page.wait_for_timeout(700)
    page.keyboard.up("w")
    page.keyboard.down("d")
    page.mouse.move(bounds["x"] + bounds["width"] * 0.625,
                    bounds["y"] + bounds["height"] * 0.445)
    page.mouse.down()
    page.wait_for_timeout(700)
    page.mouse.up()
    page.keyboard.up("d")


def choose_faction(page, server, nickname, timeout_seconds):
    # A slow renderer can resync after the local team prediction and leave
    # the real server roster unchanged. Only the server can confirm a join.
    wait_for_server_players(page, server, [nickname], timeout_seconds)
    focus_game_canvas(page)
    page.keyboard.press("a", delay=200)
    return wait_for_server_players(page, server, [nickname], timeout_seconds,
                                   require_playing=True, team_page=page)


def assert_live_transport(before, after, args, label):
    assert after["initialSnapshot"] and after["clientIdReceived"], label + ": no initial game state"
    assert after["drawCalls"] > before["drawCalls"], label + ": gameplay stopped rendering"
    for counter in ("sentMessages", "receivedMessages", "sentBytes", "receivedBytes"):
        assert sum(c[counter] for c in after["channels"]) > sum(c[counter] for c in before["channels"]), label + ": game traffic stopped: " + counter
    assert any(p["connectionState"] == "connected" for p in after["peers"]), label + ": peer disconnected"
    assert any(c["readyState"] == "open" for c in after["channels"]), label + ": data channel closed"
    assert all(not p["iceServers"] for p in after["peers"]), label + ": unexpected external STUN/TURN"
    if args.expected_server_ip:
        selected = [s.get("candidate", {}) for p in after["peers"] for s in p.get("selectedRemoteCandidates", [])]
        assert any((s.get("address") or s.get("ip")) == args.expected_server_ip and s.get("port") == args.expected_udp_port and s.get("protocol") == "udp" for s in selected), label + ": wrong selected LAN UDP endpoint: " + repr(selected)


def wait_for_server_players(page, server, names, timeout_seconds, require_playing=False, team_page=None):
    deadline = time.monotonic() + min(timeout_seconds, 60)
    next_choice = time.monotonic() + 8
    retries = 0
    while True:
        current = page.evaluate("async () => (await fetch('/server_list_json', {cache:'no-store'})).json()")
        updated = next((s for s in current if s.get("browser_connect_string") == server["browser_connect_string"]), None)
        roster_keys = ("players_resistance", "players_metropolis") if require_playing else ("players_resistance", "players_metropolis", "players_spectating")
        players = [player for key in roster_keys for player in (updated or {}).get(key, [])]
        if set(names).issubset({player.get("nickname") for player in players}):
            assert updated.get("num_online_humans", 0) >= len(names), "The server omitted a test player from its human count"
            if require_playing:
                spectators = {player.get("nickname") for player in updated.get("players_spectating", [])}
                assert not set(names) & spectators, "A test player is still listed as a spectator"
            return updated
        if team_page is not None and time.monotonic() >= next_choice and retries < 4:
            spectators = {p.get("nickname") for p in (updated or {}).get("players_spectating", [])}
            if names[0] in spectators:
                # Use normal menu input. M opens team selection when spectating.
                # If it was already open, A alone is sufficient on the next try.
                retries += 1
                print(f"{names[0]} still spectating on the server, selecting a team again ({retries}).", flush=True)
                team_page.bring_to_front()
                if retries % 2:
                    team_page.keyboard.press("m", delay=200)
                    team_page.wait_for_timeout(650)
                team_page.keyboard.press("a", delay=200)
                next_choice = time.monotonic() + 8
        assert time.monotonic() < deadline, "The native server never advertised all test players " + ("in a playing faction: " if require_playing else "as connected: ") + repr(names)
        page.wait_for_timeout(1000)


def main():
    args = arguments()
    args.origin = args.origin.rstrip("/")
    origin = urlsplit(args.origin)
    assert origin.scheme in ("http", "https") and origin.netloc
    assert 1 <= len(args.nickname) <= 20
    args.output.mkdir(parents=True, exist_ok=True)
    report = {"origin": args.origin, "mode": "menu-only" if args.menu_only else "full-integration", "passed": False}
    logs, requests, responses, socket_urls, errors = [], [], [], [], []
    second_logs, second_requests, second_responses, second_sockets, second_errors = [], [], [], [], []
    console_stream = (args.output / "console.jsonl").open("w")
    second_console_stream = None

    def log_console(message):
        event = {"type": message.type, "text": message.text}
        logs.append(event)
        console_stream.write(json.dumps(event) + "\n")
        console_stream.flush()

    def log_second_console(message):
        event = {"type": message.type, "text": message.text}
        second_logs.append(event)
        second_console_stream.write(json.dumps(event) + "\n")
        second_console_stream.flush()

    browser = page = second_context = second_page = None
    timeout = args.timeout * 1000
    launch_args = ["--no-sandbox", "--disable-dev-shm-usage", "--use-gl=angle",
                   "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                   "--autoplay-policy=no-user-gesture-required", "--no-proxy-server",
                   "--disable-background-timer-throttling", "--disable-renderer-backgrounding",
                   "--disable-backgrounding-occluded-windows"]
    if args.certificate:
        public = subprocess.check_output(["openssl", "x509", "-pubkey", "-noout", "-in", str(args.certificate)])
        spki = subprocess.check_output(["openssl", "pkey", "-pubin", "-outform", "DER"], input=public)
        launch_args.append("--ignore-certificate-errors-spki-list=" + base64.b64encode(hashlib.sha256(spki).digest()).decode())
    pw = sync_playwright().start()
    try:
        browser = pw.chromium.launch(headless=True, executable_path=args.chromium, args=launch_args)
        context = browser.new_context(viewport=CI_VIEWPORT, device_scale_factor=CI_PIXEL_RATIO)
        context.add_init_script(OBSERVER)
        page = context.new_page()
        page.on("console", log_console)
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("request", lambda request: requests.append(request.url))
        page.on("response", lambda response: responses.append({"url": response.url, "status": response.status, "content_type": response.headers.get("content-type", "")}))
        page.on("websocket", lambda socket: socket_urls.append(socket.url))
        if not args.menu_only:
            page.goto(args.origin, wait_until="domcontentloaded", timeout=timeout)
            page.locator("#nickname").fill(args.nickname)
            page.wait_for_function("document.querySelector('#join')?.disabled === false", timeout=timeout)
            server_list = page.evaluate("async () => (await fetch('/server_list_json', {cache:'no-store'})).json()")
            server = next(s for s in server_list if s.get("browser_connect_string") and s.get("server_version", "").startswith("4.5.0"))
            report["server_before_join"] = server
            page.screenshot(path=str(args.output / "landing.png"))
            page.locator("#join").click()
            page.wait_for_url("**/game/**", timeout=timeout)
            assert page.evaluate("localStorage.getItem('hypersomnia-local-nickname')") == args.nickname
            assert urlsplit(page.url).path == "/game/" + server["browser_connect_string"]
            page.bring_to_front()
            wait_for_game_connection(page, timeout)
            choose_faction(page, server, args.nickname, args.timeout)
            before_input = read_state(page)
            exercise_game_input(page)
            page.wait_for_timeout(2500)
            after_input = read_state(page)
            assert_live_transport(before_input, after_input, args, args.nickname)
            report["gameplay"] = after_input
            report["server_with_test_player"] = wait_for_server_players(page, server, [args.nickname], args.timeout, require_playing=True)
            page.screenshot(path=str(args.output / "gameplay.png"))
            print("PASS: native server received the player; WebRTC data channel carried live game traffic.", flush=True)

            # A second storage partition creates an independent account and ICE
            # transport. Both peers must share the one published UDP socket.
            second_name = args.nickname[:19] + "2"
            if second_name == args.nickname:
                second_name = args.nickname[:19] + "3"
            report["second_client"] = {"nickname": second_name}
            second_console_stream = (args.output / "second-console.jsonl").open("w")
            second_context = browser.new_context(viewport=CI_VIEWPORT, device_scale_factor=CI_PIXEL_RATIO)
            second_context.add_init_script(OBSERVER)
            second_page = second_context.new_page()
            delay_evidence = {"requested_delay_seconds": SIGNALLING_DELAY_SECONDS,
                              "buffered_messages": 0, "released_messages": 0}
            report["second_client"]["signalling_delay"] = delay_evidence
            signalling_delay = SignallingDelay(delay_evidence)
            signalling_origin = ("wss" if origin.scheme == "https" else "ws") + "://" + origin.netloc
            second_page.route_web_socket(signalling_origin + "/signal/**", signalling_delay.route)
            second_page.on("console", log_second_console)
            second_page.on("pageerror", lambda error: second_errors.append(str(error)))
            second_page.on("request", lambda request: second_requests.append(request.url))
            second_page.on("response", lambda response: second_responses.append({"url": response.url, "status": response.status, "content_type": response.headers.get("content-type", "")}))
            second_page.on("websocket", lambda socket: second_sockets.append(socket.url))
            second_page.goto(args.origin, wait_until="domcontentloaded", timeout=timeout)
            assert second_page.evaluate("localStorage.getItem('hypersomnia-local-nickname')") is None, "The second context reused the first player's storage"
            second_page.locator("#nickname").fill(second_name)
            second_page.wait_for_function("document.querySelector('#join')?.disabled === false", timeout=timeout)
            second_page.locator("#join").click()
            second_page.wait_for_url("**/game/**", timeout=timeout)
            assert second_page.evaluate("localStorage.getItem('hypersomnia-local-nickname')") == second_name
            assert urlsplit(second_page.url).path == "/game/" + server["browser_connect_string"]
            second_page.bring_to_front()
            signalling_delay.release(second_page, args.timeout)
            wait_for_game_connection(second_page, timeout)
            choose_faction(second_page, server, second_name, args.timeout)
            # The first client may be idle while the second initializes on
            # software rendering. Bring it back and check the authoritative roster.
            page.bring_to_front()
            first_roster = wait_for_server_players(page, server, [args.nickname, second_name], args.timeout)
            if args.nickname in {p["nickname"] for p in first_roster.get("players_spectating", [])}:
                choose_faction(page, server, args.nickname, args.timeout)
            overlap_started = time.monotonic()
            first_before_pair, second_before_pair = read_state(page), read_state(second_page)
            exercise_game_input(page)
            exercise_game_input(second_page)
            concurrent_server = wait_for_server_players(page, server, [args.nickname, second_name], args.timeout, require_playing=True)
            page.wait_for_timeout(1000)
            first_with_peer, second_with_peer = read_state(page), read_state(second_page)
            assert_live_transport(first_before_pair, first_with_peer, args, args.nickname + " with second peer")
            assert_live_transport(second_before_pair, second_with_peer, args, second_name + " with first peer")
            report["concurrent_gameplay"] = {
                "names": [args.nickname, second_name],
                "overlap_seconds": round(time.monotonic() - overlap_started, 3),
                "server_with_both_players": concurrent_server,
                "first_client": first_with_peer,
                "second_client": second_with_peer,
            }
            report["second_client"]["gameplay"] = second_with_peer
            page.screenshot(path=str(args.output / "gameplay-with-peer.png"))
            second_page.screenshot(path=str(args.output / "second-gameplay.png"))
            second_context.close()
            page.bring_to_front()
            page.wait_for_timeout(1000)
            first_after_peer_closed = read_state(page)
            assert_live_transport(first_with_peer, first_after_peer_closed, args, args.nickname + " after second peer left")
            report["gameplay_after_second_disconnect"] = first_after_peer_closed
            print("PASS: two independent players exchanged live game traffic through the published UDP port; the first survived the second disconnect.", flush=True)

        page.goto(args.origin + "/menu", wait_until="domcontentloaded", timeout=timeout)
        game_is_rendering(page, timeout)
        page.wait_for_timeout(1500)
        report["menu"] = read_state(page)
        page.screenshot(path=str(args.output / "menu.png"))
        relevant = [r for r in responses if urlsplit(r["url"]).path.endswith(("/Hypersomnia.js", "/Hypersomnia.wasm", "/Hypersomnia.data"))]
        for name in ("Hypersomnia.js", "Hypersomnia.wasm", "Hypersomnia.data"):
            assert any(r["url"].split("?")[0].endswith("/" + name) and r["status"] == 200 for r in relevant), "Missing successful local engine asset: " + name
        assert all(urlsplit(r["url"]).netloc == origin.netloc for r in relevant)
        assert any(r["url"].endswith(".wasm") and r["content_type"].startswith("application/wasm") for r in relevant), "WASM served with incorrect content type"
        external = [url for url in requests + socket_urls + second_requests + second_sockets if urlsplit(url).scheme in ("http", "https", "ws", "wss") and urlsplit(url).netloc != origin.netloc]
        assert not external, "Unexpected external network requests: " + repr(external)
        assert not errors + second_errors, "Uncaught browser errors: " + repr(errors + second_errors)
        report["passed"] = True
        print("PASS: actual WASM main menu rendered with local assets and no external network requests.", flush=True)
    except Exception as error:
        report["failure"] = str(error)
        if page and not page.is_closed():
            try:
                report["last_state"] = read_state(page)
                page.screenshot(path=str(args.output / "failure.png"))
            except Exception:
                pass
        if second_page and not second_page.is_closed():
            try:
                report["second_client"]["last_state"] = read_state(second_page)
                second_page.screenshot(path=str(args.output / "second-failure.png"))
            except Exception:
                pass
        raise
    finally:
        report.update({"requests": requests, "responses": responses, "websockets": socket_urls, "page_errors": errors})
        if "second_client" in report:
            report["second_client"].update({"requests": second_requests, "responses": second_responses, "websockets": second_sockets, "page_errors": second_errors})
            (args.output / "second-console.json").write_text(json.dumps(second_logs, indent=2))
        (args.output / "report.json").write_text(json.dumps(report, indent=2))
        (args.output / "console.json").write_text(json.dumps(logs, indent=2))
        if browser and browser.is_connected():
            browser.close()
        pw.stop()
        console_stream.close()
        if second_console_stream:
            second_console_stream.close()


if __name__ == "__main__":
    main()

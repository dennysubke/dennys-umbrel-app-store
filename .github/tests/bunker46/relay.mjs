// A NIP-01 relay for this test's encrypted NIP-46 requests and responses.
import { readFileSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:https';
import { matchFilter } from 'nostr-tools';
import { WebSocketServer } from 'ws';

const https = createServer({ cert: readFileSync('relay.crt'), key: readFileSync('relay.key') });
const relay = new WebSocketServer({ server: https });
const subscriptions = new Map();
const history = new Map();
relay.on('connection', socket => {
  const filters = new Map();
  subscriptions.set(socket, filters);
  socket.on('close', () => subscriptions.delete(socket));
  const send = (...message) => socket.send(JSON.stringify(message));
  socket.on('message', raw => {
    const [op, arg, ...rest] = JSON.parse(raw);
    if (op === 'REQ') {
      filters.set(arg, rest);
      for (const event of history.values()) {
        if (rest.some(f => f.limit !== 0 && matchFilter(f, event))) send('EVENT', arg, event);
      }
      send('EOSE', arg);
    } else if (op === 'CLOSE') {
      filters.delete(arg);
    } else if (op === 'EVENT' && arg.kind === 24133) {
      history.set(arg.id, arg);
      send('OK', arg.id, true, '');
      for (const [peer, active] of subscriptions) {
        for (const [id, rules] of active) {
          if (rules.some(rule => matchFilter(rule, arg))) peer.send(JSON.stringify(['EVENT', id, arg]));
        }
      }
    }
  });
});
https.listen(0, '0.0.0.0', () => writeFileSync('relay.port', String(https.address().port)));

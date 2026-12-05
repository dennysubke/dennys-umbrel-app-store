import assert from 'node:assert/strict';
import { readFileSync, writeFileSync } from 'node:fs';
import { generateSecretKey, getPublicKey, verifyEvent } from 'nostr-tools';
import { BunkerSigner, parseBunkerInput } from 'nostr-tools/nip46';

if (process.argv[2] === 'keys') {
  const signer = generateSecretKey();
  writeFileSync('import.json', JSON.stringify({
    nsecHex: Buffer.from(signer).toString('hex'), publicKey: getPublicKey(signer), label: 'Umbrel CI',
  }), { mode: 0o600 });
  writeFileSync('client.key', generateSecretKey(), { mode: 0o600 });
} else {
  const pointer = await parseBunkerInput(readFileSync('pairing', 'utf8').trim());
  assert.deepEqual(pointer.relays, [process.env.TEST_RELAY]);
  assert.equal(pointer.pubkey, JSON.parse(readFileSync('import.json')).publicKey);
  const remote = BunkerSigner.fromBunker(new Uint8Array(readFileSync('client.key')), pointer);
  await remote.connect();
  const note = { kind: 1, content: 'Umbrel integration test', tags: [], created_at: Math.floor(Date.now() / 1000) };
  const signed = await remote.signEvent(note);
  assert.equal(signed.pubkey, pointer.pubkey);
  assert.equal(signed.content, note.content);
  assert.ok(verifyEvent(signed));
  await assert.rejects(remote.signEvent({ ...note, kind: 7 }), /permission|allowed|denied/i);
  await remote.close();
  process.stdout.write('Verified a signed note and a denied event kind.\n');
  process.exit(0);
}

// Seed the old, private test network through its real service APIs.
async function seed() {
  const signup = await fetch('http://auth:9999/signup', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email: 'previous@example.com', password: 'Disposable-fixture-128!' }),
  })
  if (!signup.ok || !(await signup.json()).user?.id) throw Error('Could not create fixture user')
  const headers = { Authorization: 'Bearer ' + process.env.SERVICE_KEY }
  const bucket = await fetch('http://storage:5000/bucket', {
    method: 'POST', headers: { ...headers, 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: 'previous-bucket', name: 'previous-bucket', public: false }),
  })
  if (!bucket.ok) throw Error('Could not create fixture bucket: ' + bucket.status)
  const object = await fetch('http://storage:5000/object/previous-bucket/record.txt', {
    method: 'POST', headers: { ...headers, 'Content-Type': 'text/plain' },
    body: 'Stored before the update',
  })
  if (!object.ok) throw Error('Could not upload fixture object: ' + object.status)
  console.log('Created a user and private object in the previous release')
}
seed().catch(error => { console.error(error.message); process.exitCode = 1 })

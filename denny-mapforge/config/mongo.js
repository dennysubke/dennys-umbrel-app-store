// The Rails service can read and write only the Mapforge database.
const password = process.env.MAPFORGE_DB_PASSWORD
if (!password) throw new Error('Missing Mapforge database password')
db.getSiblingDB('mapforge').createUser({
  user: 'mapforge',
  pwd: password,
  roles: [{role: 'readWrite', db: 'mapforge'}]
})

// Runs once inside Mongo's loopback-only initialization server.
db.getSiblingDB('OpenSignDB').createUser({
  user: 'opensign',
  pwd: process.env.OPENSIGN_DB_PASSWORD,
  roles: [{role: 'dbOwner', db: 'OpenSignDB'}]
})

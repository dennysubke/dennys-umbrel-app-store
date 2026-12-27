db.getSiblingDB('gathio').createUser({
  user: 'gathio',
  pwd: process.env.GATHIO_DB_PASSWORD,
  roles: [{role: 'readWrite', db: 'gathio'}]
});

/* MongoDB 4.4 shell script: preserve existing replica sets and data. */
(function () {
  var status;
  try {
    status = db.adminCommand({ replSetGetStatus: 1 });
  } catch (error) {
    status = error;
  }

  if (status.ok !== 1) {
    // NotYetInitialized is the only condition that permits initialization.
    // Authentication, storage and configuration errors must not be hidden.
    if (status.code !== 94) {
      print("Unable to inspect the Overleaf replica set.");
      printjson(status);
      quit(1);
    }
    var initialized = rs.initiate({
      _id: "overleaf",
      members: [{ _id: 0, host: "mongo:27017" }]
    });
    // A concurrent initializer can win the race; never reconfigure that set.
    if (initialized.ok !== 1 && initialized.code !== 23) {
      print("Unable to initialize the Overleaf replica set.");
      printjson(initialized);
      quit(1);
    }
  }

  // A responding MongoDB process is not enough: transactions require a PRIMARY.
  for (var attempt = 0; attempt < 60; attempt += 1) {
    var primary = db.isMaster();
    if (primary.setName && primary.setName !== "overleaf") {
      print("Unexpected replica set name; refusing to reconfigure existing data.");
      quit(1);
    }
    if (primary.ok === 1 && primary.ismaster && primary.setName === "overleaf") {
      print("Overleaf replica set is ready.");
      quit(0);
    }
    sleep(2000);
  }
  print("Timed out waiting for the Overleaf replica set PRIMARY.");
  quit(1);
}());

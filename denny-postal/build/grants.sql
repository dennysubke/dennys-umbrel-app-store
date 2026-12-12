-- Each mail server gets its own database. Keep global privileges with root.
GRANT ALL PRIVILEGES ON `postal-server-%`.* TO 'postal'@'%';

#!/bin/sh
set -eu
cd /usr/src/nextcloud
rmdir /var/www/html
ln -s /usr/src/nextcloud /var/www/html
install -m 644 /tmp/lab/ca.pem /usr/local/share/ca-certificates/lamp-test.crt
update-ca-certificates >/dev/null 2>&1
tar -xzf /tmp/lab/connector.tgz --no-same-owner -C apps
rm /tmp/lab/connector.tgz
export NEXTCLOUD_CONFIG_DIR=/tmp/config
mkdir -m 700 /tmp/config
touch /tmp/config/CAN_INSTALL
cp /tmp/lab/files.config.php /tmp/config/lab.config.php
mv /tmp/lab/key /tmp/config/key
mv /tmp/lab/users /tmp/config/users
chown -R www-data:www-data /tmp/config
chmod 755 /tmp/lab
chmod 644 /tmp/lab/ca.pem
as_user() { runuser -u www-data -- "$@"; }
phase() { echo "$1" > /tmp/status; }
phase install
as_user php -r '$_SERVER["argv"][]="--admin-pass=".bin2hex(random_bytes(32)); require "console.php";' -- maintenance:install --no-interaction --database=sqlite --admin-user=lab-owner --data-dir=/tmp/data
phase sharing
as_user php occ app:disable firstrunwizard
as_user php occ config:app:set core shareapi_allow_links --value=no
as_user php occ config:app:set core shareapi_allow_resharing --value=no
phase trust
as_user php occ security:certificates:import /tmp/lab/ca.pem
phase connector
as_user php occ app:enable eurooffice
phase integrity
as_user php occ integrity:check-app eurooffice
phase accounts
as_user php -r '
define("OC_CONSOLE", 1);
require "lib/base.php";
$users = json_decode(file_get_contents("/tmp/config/users"), true, 8, JSON_THROW_ON_ERROR);
foreach ($users as $name=>$password) {
    if (!OC::$server->getUserManager()->createUser($name, $password)) {exit(1);}
}
unlink("/tmp/config/users");'
phase apache
exec apache2-foreground

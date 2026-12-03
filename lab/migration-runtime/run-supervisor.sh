#!/bin/sh
set -eu

SUPERVISOR_USERNAME=$(php -r 'require "/srv/misp3/app/Config/config.php"; echo $config["SimpleBackgroundJobs"]["supervisor_user"];')
SUPERVISOR_PASSWORD=$(php -r 'require "/srv/misp3/app/Config/config.php"; echo $config["SimpleBackgroundJobs"]["supervisor_password"];')
: "${SUPERVISOR_USERNAME:?missing Supervisor user}" "${SUPERVISOR_PASSWORD:?missing Supervisor password}"
export SUPERVISOR_USERNAME SUPERVISOR_PASSWORD
export NUM_WORKERS_DEFAULT=1 NUM_WORKERS_PRIO=1 NUM_WORKERS_EMAIL=1 NUM_WORKERS_UPDATE=1 NUM_WORKERS_CACHE=1
exec /usr/local/bin/supervisord -c /tmp/misp-runtime-supervisord.conf

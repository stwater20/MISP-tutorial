# Reproduce the isolated MISP 3.0 migration and runtime rehearsal

Run this with the repository's fictional lab. The source is the Compose stack using MISP 2.5.53. The target runs the MISP `3.0_wip` source fixed at commit `76dc5858bc2a0bb9fb9729de1b9ef6b16e14257d`. First run the migration against an isolated database, then start a loopback-only web runtime on that copy. The rollback uses another database volume and loopback port.

The [official Git installation migration](https://www.circl.lu/doc/misp/upgrade-2-5-to-3-0/index.html) covers Ubuntu with Apache and Supervisor. This Docker exercise starts 3.0 code on a restored copy, using the 2.5.53 images for PHP, Supervisor and Nginx. Run the command blocks in Bash, starting in the repository root.

## Back up the source

Set `SOURCE_PROJECT` to the fictional Compose project actually running on your Docker context. The default for the repository is `sectools-misp-lab`. Complete `verify.py` first. Pause any fixture writers before taking the snapshot.

```sh
umask 077
set -euo pipefail
LAB="$PWD/lab"
SOURCE_PROJECT=sectools-misp-lab
REHEARSAL="$(mktemp -d)"
REV=76dc5858bc2a0bb9fb9729de1b9ef6b16e14257d

cd "$LAB"
docker compose -p "$SOURCE_PROJECT" exec -T db sh -c \
  'exec mariadb-dump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction --add-drop-table --routines --triggers --databases misp' \
  > "$REHEARSAL/misp25.sql"

SOURCE_CORE="$(docker compose -p "$SOURCE_PROJECT" ps -q misp-core)"
mkdir "$REHEARSAL/config"
docker cp "$SOURCE_CORE:/var/www/MISP/app/Config/database.php" "$REHEARSAL/config/database.php"
docker cp "$SOURCE_CORE:/var/www/MISP/app/Config/config.php" "$REHEARSAL/config/config.php"
```

The SQL, configuration, and environment files can contain secrets. Keep them in the private rehearsal directory. Do not upload them with verification evidence.

## Restore into another project and stage the 3.0 CLI

Use new project and container names. Do not reuse a project that contains anything you want to preserve.

```sh
TARGET=sectools-migration-rehearsal
CLI=sectools-migration-rehearsal-cli

cd "$LAB"
docker compose -p "$TARGET" up -d --wait db redis
docker compose -p "$TARGET" exec -T db sh -c \
  'exec mariadb -uroot -p"$MYSQL_ROOT_PASSWORD"' < "$REHEARSAL/misp25.sql"

git init -q "$REHEARSAL/source"
git -C "$REHEARSAL/source" remote add origin https://github.com/MISP/MISP.git
git -C "$REHEARSAL/source" fetch --depth 1 origin "$REV"
git -C "$REHEARSAL/source" checkout --detach FETCH_HEAD
test "$(git -C "$REHEARSAL/source" rev-parse HEAD)" = "$REV"
git -C "$REHEARSAL/source" submodule update --init --depth 1 \
  app/Lib/cakephp app/files/misp-iconify app/files/misp-objects \
  app/files/misp-workflow-blueprints app/files/misp-event-templates
```

The pinned checkout keeps the exercise reproducible as the branch advances. The CLI container uses the lab's PHP 8.4 runtime, with the target code and Composer dependencies in a separate path. The PHP image's application entry point is bypassed.

```sh
docker run -d --name "$CLI" --network "${TARGET}_default" --network-alias misp-core --entrypoint sleep \
  ghcr.io/misp/misp-docker/misp-core:v2.5.53 infinity
docker exec "$CLI" mkdir -p /srv/misp3/app/tmp/cache/models /srv/misp3/app/tmp/cache/persistent /srv/misp3/app/tmp/logs
COPYFILE_DISABLE=1 tar --no-xattrs -C "$REHEARSAL/source" --exclude=.git -cf "$REHEARSAL/source.tar" .
docker cp - "$CLI:/srv/misp3/" < "$REHEARSAL/source.tar"

docker cp "$REHEARSAL/config/database.php" "$CLI:/srv/misp3/app/Config/database.php"
docker cp "$REHEARSAL/config/config.php" "$CLI:/srv/misp3/app/Config/config.php"
docker exec "$CLI" sh -c 'chown -R www-data:www-data /srv/misp3 && chmod 600 /srv/misp3/app/Config/config.php /srv/misp3/app/Config/database.php'
docker exec -u www-data -w /srv/misp3/app "$CLI" sh -c \
  'cp Config/bootstrap.default.php Config/bootstrap.php && cp Config/core.default.php Config/core.php'
docker exec -u www-data "$CLI" php -r '
  $path = "/srv/misp3/app/Config/config.php";
  require $path;
  $config["MISP"]["background_jobs"] = false;
  $config["MISP"]["disable_emailing"] = true;
  $config["MISP"]["external_baseurl"] = "";
  file_put_contents($path, "<?php\n\$config = " . var_export($config, true) . ";\n");
'

docker run --rm --entrypoint cat \
  composer@sha256:5b2137f112f939a92788ceb5e55f54859d9dbf467a44037cf7760bdda949f365 \
  /usr/bin/composer > "$REHEARSAL/composer.phar"
docker cp "$REHEARSAL/composer.phar" "$CLI:/tmp/composer.phar"
docker exec "$CLI" chmod 644 /tmp/composer.phar
docker exec -u www-data -e COMPOSER_HOME=/tmp/composer-workshop "$CLI" \
  php /tmp/composer.phar --working-dir=/srv/misp3/app install --no-dev --no-interaction --prefer-dist
```

The target's copied database configuration should point at `db` on the isolated target network. Its Redis instance is also isolated. Keep the target's web and background writers stopped during the database conversion.

## Run and verify the migration

```sh
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Admin schemaDiagnostics
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Admin runUpgrade
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Admin schemaDiagnostics
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake AttributeValue verify
```

Require zero failed and pending migrations. The value verifier can no longer compare the old text columns after the conversion drops them. For the separate content check, compare the source or rollback Attributes' `value1` and `value2` with joins from the migrated `value1_id` and `value2_id` to `attribute_values.value`. Keep the same Event UUID, Attribute type and detection flags, and Object UUID across the comparison.

## Verify the 3.0 web runtime, queue and correlation

Choose the free loopback port for the target. Keep the same DB and Redis in this project. Use the foreground PHP-FPM run by Supervisor with the lab's Nginx image. The disposable runtime container maps the Nginx document-root path to the staged 3.0 source. Nginx reads a separate, read-only volume populated from the target webroot. This section assumes the target has no sync peers or enabled feeds, which the check below verifies. Email is disabled for the target.

```sh
cd "$LAB"
PORT=18104
FILES="$LAB/migration-runtime"
mkdir "$REHEARSAL/check"
cp "$LAB/http-check.py" "$LAB/misplab.py" "$LAB/migration-runtime-check.py" "$REHEARSAL/check/"
sed "s/^MISP_HTTP_PORT=.*/MISP_HTTP_PORT=$PORT/" "$LAB/.env" > "$REHEARSAL/check/.env"
runtime_compose() {
  docker compose --env-file "$REHEARSAL/check/.env" -p "$TARGET" \
    -f "$LAB/compose.yaml" -f "$FILES/compose.web.yaml" "$@"
}
remote_counts="$(runtime_compose exec -T db sh -c \
  'exec mariadb -uroot -p"$MYSQL_ROOT_PASSWORD" --batch --skip-column-names misp -e "SELECT COUNT(*) FROM servers UNION ALL SELECT COUNT(*) FROM feeds WHERE enabled = 1;"')"
test "$remote_counts" = "$(printf '0\n0')"

docker exec "$CLI" sh -c 'mv /var/www/MISP /var/www/misp25-image && ln -s /srv/misp3 /var/www/MISP'
for file in fpm.conf supervisord.conf run-supervisor.sh; do
  docker exec -i "$CLI" sh -c 'cat > "/tmp/misp-runtime-$1"' sh "$file" < "$FILES/$file"
done
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Admin setSetting MISP.baseurl "http://localhost:$PORT"
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Admin setSetting MISP.background_jobs true
runtime_compose up -d --no-start --no-deps misp-nginx
docker exec "$CLI" tar -C /srv/misp3/app/webroot -cf - . |
  docker run --rm -i --network none -v "${TARGET}_rehearsal_webroot:/static" --entrypoint sh \
    ghcr.io/misp/misp-docker/misp-core:v2.5.53 -c 'tar -xf - -C /static && chmod -R a+rX /static'
docker exec -d "$CLI" sh /tmp/misp-runtime-run-supervisor.sh
runtime_compose up -d --no-deps --wait misp-nginx
```

Confirm the migrated event page with a password session and read the platform version and fixture with the Auth key. Queue publication of a new Distribution 0 draft with the priority Worker stopped. Then start the workers and check the same job and event. The publication action is the no-alert `/events/publish` route.

```sh
cd "$REHEARSAL/check"
python3 http-check.py --expect-version 3.0.0 --event-uuid 99f6f54e-d6ce-5b2a-bea3-bdbf6fda1b87
WORK_EVENT="$(python3 -c 'from uuid import uuid4; print(uuid4())')"
python3 migration-runtime-check.py queue "$WORK_EVENT"
for queue in default prio email cache update scheduler; do
  docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Admin startWorker "$queue"
done
python3 migration-runtime-check.py complete "$WORK_EVENT"
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Admin jobGenerateCorrelation
python3 migration-runtime-check.py correlation
```

Expect `Waiting` with the draft still unpublished. After starting the workers, expect `Completed` with 100% progress and the same Event published at Distribution 0. Run recorrelation on the small sample, then confirm the original related Event through the API. This exercise checks the six worker processes and exercises the priority queue with one job.

## Rehearse attachment, GPG and peer recovery

Before the SQL snapshot, create a private fictional Event in 2.5.53 and attach a plain text file of your choice. Record its Event ID, Attribute ID and Attribute UUID. Download it from `GET /attributes/download/{attribute_id}` and save the bytes privately for comparison. For the local-storage layout in this Compose lab, include the attachment bytes and the GPG home in the same recovery point. With the source writers stopped, back them up separately from the SQL. Use the numeric IDs from your own fixture.

```sh
docker exec "$SOURCE_CORE" tar -C /var/www/MISP/app/files -cf - "$ATTACH_EVENT/$ATTACH_ID" > "$REHEARSAL/attachment.tar"
docker exec "$SOURCE_CORE" tar --exclude='S.gpg-agent*' -C /var/www/MISP -cf - .gnupg > "$REHEARSAL/gnupg.tar"
docker exec -u www-data "$SOURCE_CORE" gpg --homedir /var/www/MISP/.gnupg --batch --armor --export > "$REHEARSAL/original-public.asc"
```

If the source container itself is stopped, read its named volumes through a temporary container instead of starting the application writers. Keep the keyring archive, passphrase and copied configuration in private storage. For external attachment storage, use the storage provider's matching recovery point and test that path separately.

Before restoring the files, use the target API to compare the Attribute UUID and test download. In the rehearsal the metadata was visible and the download returned HTTP 404. Then restore the file and keyring to the isolated target. The target already has the source GPG configuration and passphrase from the protected configuration backup.

```sh
docker exec -i "$CLI" tar -C /srv/misp3/app/files -xf - < "$REHEARSAL/attachment.tar"
docker exec -i "$CLI" tar -C /srv/misp3 -xf - < "$REHEARSAL/gnupg.tar"
docker exec "$CLI" sh -c 'chown -R www-data:www-data /srv/misp3/.gnupg && chmod 700 /srv/misp3/.gnupg'
```

Download the same Attribute again and compare the complete bytes and SHA-256. For a separate GPG check, call `POST /cryptographicKeys/serverSign` with the compact JSON payload `{"check":"misp3-gpg-recovery"}` and authorized lab credentials. Decode the returned Base64 signature. On this revision, the endpoint signs the payload with whitespace removed, so write the same compact bytes to a file without a trailing newline. In a fresh `GNUPGHOME` that has only `original-public.asc`, run `gpg --verify signature.bin payload.json`. Verify again with a changed payload and expect failure.

For sync, publish two **new** fictional Events on 2.5.53 after taking the SQL snapshot. Use Distribution 2 for one and Distribution 0 for the other. Create a Sync user belonging to a different local organization from the event creator, with a short-lived Auth key. Verify the key sees the Distribution 2 Event and cannot see the Distribution 0 Event. Attach only the 2.5 nginx and 3.0 app to a private Docker bridge. Add the 2.5 server in 3.0 using the bridge hostname, HTTP within the lab, the source host organization, Pull enabled, Push disabled, and Internal disabled. Use **Test Connection** to check the source version. On the tested revision, the REST create request returned HTTP 500 during response serialization after saving the row. Check the saved server list and connection before retrying to avoid creating a duplicate.

```sh
docker exec -u www-data -w /srv/misp3/app "$CLI" Console/cake Server pull "$SITE_ADMIN_ID" "$PEER_SERVER_ID" full
```

Check both Event UUIDs in 3.0. Expect the allowed Event to arrive at Distribution 1 with its original UUID and domain, and the private Event to remain absent. Repeat the pull and verify the same local ID with no duplicate. Revoke the lab Sync key and verify that the API rejects it. This exercises the native pull path with the stated version pair. For protected Event propagation, test the receiving peer's signature policy separately.

For local enrichment, attach a lab-only `misp-modules` 3.1.6 container with the `misp-modules` network alias and confirm the target's enrichment URL points to it. Enable the YARA syntax validator and reuse the valid and malformed rule requests from `lab/modules-check.py`. This portion does not require external lookups.

## Verify a protected Event over the external-style pull

Use the isolated 2.5.53 source and 3.0 receiver from the previous exercise. Use the same dedicated Sync user and external-style pull-only link. Keep the source's private key on the source. There should be no signing private key on the receiver. Use an unrelated lab public key for the negative control. Confirm the two fingerprints independently before adding them to the fixtures.

1. Create two Distribution 2 Events after the snapshot. On the source, protect both Events, add the source public key to the first and the unrelated public key to the second, then publish both. The administrative actions are `POST /events/protect/{id}`, `POST /cryptographicKeys/add/Event/{id}` with a `CryptographicKey` of type `pgp` and the armored public key in `key_data`, and `POST /events/publish/{id}`.
2. Run `Console/cake Server pull "$SITE_ADMIN_ID" "$PEER_SERVER_ID" full` in the 3.0 target. The first Event should arrive with its original UUID, the protected flag, the source's authorized fingerprint, and Distribution 1. The second should stay absent. Use `/events/restSearch` to verify the Event and compare the stored fingerprint from the Event's key record. On the pinned revision, the single-Event REST view tried to sign its response and returned HTTP 500 on the receiver without a private key.
3. On the receiver's fictional Event, add the unrelated public key and remove the source public key from the allowed list. Publish an edit to that same protected Event on the source using its original configuration. Pull again. The job should report one failed pull, and the receiver should retain the old contents.
4. Add the source's original public key back to the authorized list on the receiver. Repeat the pull. Check that the same UUID and local ID now have the edited content, that the protected flag remains set, and that the API finds one copy. Revoke the lab key and confirm the source rejects it.

This tests inbound signature enforcement against the receiver's existing authorized fingerprints. Leave partner trust lists alone while testing the procedure on real infrastructure. For production changes, confirm fingerprints out of band and verify the intended relay path before changing authorization. See the [MISP signing and synchronization guide](https://www.circl.lu/doc/misp/cryptographic-keys/index.html).

## Restore the same backup to 2.5.53

Restore into a third project using another free, loopback-only port. The 3.0 database stays in its own project.

```sh
mkdir "$REHEARSAL/rollback"
cp "$LAB/compose.yaml" "$LAB/http-check.py" "$LAB/misplab.py" "$REHEARSAL/rollback/"
sed 's/^MISP_HTTP_PORT=.*/MISP_HTTP_PORT=18092/' "$LAB/.env" > "$REHEARSAL/rollback/.env"
cd "$REHEARSAL/rollback"
ROLLBACK=sectools-migration-rollback
docker compose -p "$ROLLBACK" up -d --wait db
docker compose -p "$ROLLBACK" exec -T db sh -c \
  'exec mariadb -uroot -p"$MYSQL_ROOT_PASSWORD"' < "$REHEARSAL/misp25.sql"
docker compose -p "$ROLLBACK" up -d --wait
python3 http-check.py
python3 -c "from misplab import find_event; e=find_event('99f6f54e-d6ce-5b2a-bea3-bdbf6fda1b87'); assert e and e['published'] and len(e['Attribute']) == 4 and len(e['Object']) == 1"
```

This validates rollback to the old application and restored database for the sample. Test production attachments, GPG and integrations on their own recovery points. When finished with disposable lab resources, remove the named exercise projects and standalone PHP container. Use volume removal only on those disposable projects, and handle the private backups under your own retention rules.

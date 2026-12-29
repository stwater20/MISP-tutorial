#!/bin/sh
# Run only inside the disposable source nginx. /tmp and conf.d are tmpfs.
set -eu
umask 077
cd /tmp

issue() {
    openssl req -new -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -noenc \
        -keyout "$1.key" -out "$1.crt" -days 1 -subj "/CN=$2" \
        -CA ca.crt -CAkey ca.key -addext "subjectAltName=DNS:$2" \
        -addext 'basicConstraints=critical,CA:FALSE' -addext 'extendedKeyUsage=serverAuth'
}

case "$1" in
    first)
        mkdir tls-lab
        cd tls-lab
        openssl req -new -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -noenc \
            -keyout ca.key -out ca.crt -days 2 -subj '/CN=Disposable MISP lab CA' \
            -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' -addext 'keyUsage=critical,keyCertSign'
        issue first source.misp.test
        issue mismatch other.misp.test
        issue renewed source.misp.test
        rm ca.key
        ;;
    mismatch|renewed) cd tls-lab ;;
    *) exit 2 ;;
esac

# Keep HTTP for the local health check and loopback administration only.
cat > "$NGINX_INCLUDE_DIR/ssl.conf" <<EOF
listen 8443 ssl;
set \$origin "\$scheme:\$remote_addr";
if (\$origin !~ "^https:|^http:127[.]0[.]0[.]1$") { return 403; }
ssl_certificate /tmp/tls-lab/$1.crt;
ssl_certificate_key /tmp/tls-lab/$1.key;
ssl_protocols TLSv1.2 TLSv1.3;
EOF
nginx -t
nginx -s reload
openssl x509 -in "$1.crt" -noout -serial

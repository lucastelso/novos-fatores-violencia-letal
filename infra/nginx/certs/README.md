# Certificado local (somente desenvolvimento)

O `nginx.conf` espera dois arquivos nesta pasta:

- `local.pem` (certificado)
- `local-key.pem` (chave privada)

Gere com o [mkcert](https://github.com/FiloSottile/mkcert):

```bash
mkcert -install
mkcert -cert-file local.pem -key-file local-key.pem localhost 127.0.0.1 ::1
```

**Nada desta pasta é versionado** além deste README (ver `.gitignore`).

Sem esses arquivos o Nginx não inicia (a porta 443 está declarada). Em produção, o TLS
costuma ficar num proxy de borda; nesse caso remova `listen 443 ssl` e as linhas `ssl_*`
do `nginx.conf` e use só a porta 80.

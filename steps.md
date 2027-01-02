# Only first time


```python
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

- create .env (entrecomilla los valores con caracteres especiales, p. ej. `SECRET_KEY='...'`)
- migrate
- create super user
- db seed
- collect staticfiles
- Bread images
- create a `/etc/systemd/system/gunicron.service` file.

```
[Unit]
Description=Gunicorn daemon for Django app
After=network.target

[Service]
User=ec2-user
Group=ec2-user
WorkingDirectory=/srv/app/manolibakes
EnvironmentFile=/srv/app/.env
ExecStart=/srv/app/.venv/bin/gunicorn \
        --workers 3 \
        --bind unix:/srv/app/gunicorn.sock \
        manolibakes.wsgi:application

[Install]
WantedBy=multi-user.target
```

- Create a config file for nginx at `/etc/nginx/conf.d/app.conf`

```
server {
        listen 80;
        server_name _;

        # Bread images are allowed up to 5 MB (BREAD_IMAGE_MAX_BYTES in core/forms.py);
        # leave some headroom for multipart overhead.
        client_max_body_size 10m;

        location /static/ {
                alias /srv/app/staticfiles/;
        }

        location /media/ {
                alias /srv/app/media/;
        }

        location / {
                proxy_pass http://unix:/srv/app/gunicorn.sock;
                proxy_set_header Host $host;
                proxy_set_header X-Real-IP $remote_addr;
                proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
}
```

# Every deployment

## 1. Local: commit and push

```
git add .
git commit -m "..."
git push origin main
```

## 2. Local: sync code to the server

`manolibakes` is the ssh host alias configured in `~/.ssh/config` (or use `ec2-user@<public-IP>`). `media` is excluded so local images don't overwrite production ones.

```
rsync -avz --exclude '__pycache__' --exclude '.env' --exclude 'data' --exclude '.venv' --exclude 'media' --exclude '*.pyc' ./ manolibakes:/srv/app
```

## 3. Server: backup the database

```
cp /srv/app/data/db.sqlite3 /srv/app/data/db.sqlite3.bak-$(date +%F)
```

## 4. Server: update dependencies

```
cd /srv/app && uv sync --frozen
```

## 5. Server: migrate and collect static files

`--env-file` loads `/srv/app/.env` without going through the shell (the values may contain special characters).

```
cd /srv/app/manolibakes
uv run --no-sync --env-file /srv/app/.env python manage.py migrate
uv run --no-sync --env-file /srv/app/.env python manage.py collectstatic --noinput
```

## 6. Server: restart gunicorn

```
sudo systemctl restart gunicorn.service
sudo systemctl status gunicorn.service --no-pager
```

If something fails, check the logs:

```
journalctl -u gunicorn.service -n 50 --no-pager
```

## 7. Server: verify

Use a host allowed in `ALLOWED_HOSTS` (from `/srv/app/.env`). `curl -I http://localhost` returning `400` is expected (Django `DisallowedHost`), which means gunicorn is responding.

```
curl -I -H "Host: <allowed-host>" http://localhost
```

Expect `200` or `302` (redirect to login).

## Only if the nginx config changed

```
sudo nginx -t && sudo systemctl reload nginx
```

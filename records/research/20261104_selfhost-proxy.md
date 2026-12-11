# Self-host behind a reverse proxy (nginx)

<!-- Migrated from ignore/claude/design/selfhost-proxy.md on 2026-12-11. Links rewritten; content kept; see the file for later notes. -->

Self-host settings (Settings box in Self-host, or selfhost/config.yaml):

```yaml
public_address: hostname                       # players: /connect hostname:<game port>
public_url: https://hostname/archipelago       # owner link / Open room; the path prefixes the website's links
bind: 127.0.0.1                                # website only reachable through nginx
port: 8080                                     # internal website port nginx forwards to
# game ports go straight through (forward game_port .. game_port + room_count - 1); for wss at nginx instead,
# set game_bind: 127.0.0.1 and have nginx listen on those same port numbers (the room page shows the room's port)
```

nginx, website on a sub-path. **No `proxy_set_header X-Forwarded-Prefix` needed**: the prefix comes from
public_url's path (server.py mount_at_url_path), and it works whether nginx strips the prefix or not.

```nginx
location /archipelago/ {
    proxy_pass http://127.0.0.1:8080/;        # trailing slash: nginx strips /archipelago (either way works)
    proxy_set_header Host $host;
}
```

Not tested against a real nginx (simulated both stripping and passing the prefix; all room/tracker/header links
prefixed, static files served).

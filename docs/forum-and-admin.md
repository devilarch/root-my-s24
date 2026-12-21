# Forum and Server Admin Console

> **Since 2026-11-22: the forum has been migrated to Discuz! X3.5 (`https://blog.nanoturtle.cn/forum/`).**
> This document describes the old in-house forum (now kept at `/rms24_api/forum.php` as an archive/rollback).
> The app entry point is unchanged: `forum_gate.php` now returns `/forum/sso.php?t=<票据>`, which logs in to Discuz automatically;
> see [discuz-deployment.md](discuz-deployment.md) for migration details.

> Last updated: 2026-09-28
> Corresponding files: `server/forum_gate.php`, `server/forum.php`, `server/forum_db.php`, `announce.php`, plus `admin.php` on the server (not in the repository)

This document explains the RootMyS24 forum's **access design, data structures, and moderation model**, as well as what the admin console consists of.
The principle in one sentence: **no secrets may live in the APK** — if an open-source project's "passphrase" ships in the client, decompilation makes it public.

---

## 1. Access design: passphrase → short-lived ticket → session

```
App（关于 → 讨论区）          服务端                       浏览器/WebView
  │ 输入口令                   │                              │
  ├── POST forum_gate.php ────►│ 比对 HMAC(口令) 与存储值      │
  │                            │ 限速：同 IP+安装标识 10 分钟 20 次
  │◄── {ok, url: forum.php?t=} ─┤ 票据 = b64(payload).HMAC    │
  │                            │                              │
  ├───── 打开该 URL（WebView）─────────────────────────────────►│
                                                              │ 自己验签（同一把 hmac_key）
                                                              │ 下发会话 cookie rms24f（12h 滑动）
```

| Element | Description |
|---|---|
| Passphrase storage | The server stores only `hash_hmac('sha256', 口令, hmac_key)`, never the plaintext; changing the passphrase requires no release |
| Ticket | `base64url({"exp":…,"i":"<install 哈希前12位>"}).HMAC`, 30 minutes by default |
| Session cookie | `rms24f`, same structure as the ticket with 12-hour sliding renewal — so a ticket expiring does not kick the user out of the WebView |
| Rate limiting | Passphrase checks are rate-limited by IP + install ID; posting is rate-limited on both the install ID and the IP dimension |
| Identity | The anonymous handle is the `i` in the ticket (not reversible); a nickname may additionally be supplied when posting |
| Client-side offline validation | **Not done** — that would mean stuffing a brute-forceable verification artifact into the APK |

To deploy `forum_secret.php` (run once on the server, replacing the passphrase with your own):

```bash
php -r '$t="你的口令"; $k=bin2hex(random_bytes(32));
  file_put_contents("forum_secret.php", "<?php\nreturn [\n  \"token_hash\" => \"".hash_hmac("sha256",$t,$k)."\",\n  \"hmac_key\" => \"$k\",\n  \"ticket_ttl\" => 1800,\n  \"session_ttl\" => 43200,\n];\n");
  echo "ok\n";'
```

Database credentials live separately in `db_secret.php` (`forum_db.php` reads it first, then falls back to `forum_secret.php['db']`):

```php
<?php
return [
  'dsn'  => 'mysql:host=127.0.0.1;port=3306;dbname=rootmys24;charset=utf8mb4',
  'user' => '…',
  'pass' => '…',
];
```

Both files must be **chmod 600**, and neither belongs in the repository.

---

## 2. Data structures (tables created automatically on first visit)

| Table | Purpose | Key fields |
|---|---|---|
| `forum_users` | Accounts | `username` unique, `pass_hash` (password_hash), `role`, `banned`, `bio`, `token_version`, counters |
| `forum_threads` | Threads | `topic` category, `user_id` (nullable = anonymous), `pinned/locked/hidden` moderation flags, `views`, `likes`, `posts` |
| `forum_posts` | Posts | `thread_id`, `user_id`, `body` (plain text), `likes`, `hidden`, `ip_hash` (abuse control only) |
| `forum_likes` | Likes | `(post_id, user_id)` primary key; the unique constraint inherently prevents duplicate likes |
| `forum_bans` | Anonymous-ID bans | `install_hash` unique key + `reason` |
| `forum_rate` | Rate-limit counters | `bucket`, `rkey`, `created_at` |

Table creation is done idempotently by `rms24_schema()`: **deploying = uploading files**, with no manual SQL required.

---

## 3. User system

Two identity layers coexist: the **access layer** (passphrase ticket, deciding "can you get in") and the **account layer** (username and password, deciding "who is speaking").

| Capability | Description | Implementation notes |
|---|---|---|
| Registration | Requires a passphrase ticket; username 2–16 characters (Chinese/letters/digits/`_`/`-`, not all digits, reserved words rejected) | `password_hash(PASSWORD_DEFAULT)`, password 6–72 characters |
| Login / logout | Login state = HMAC-signed `rms24u` cookie (30 days) | payload `{uid, tv, exp}`, where `tv` = `token_version` |
| Forced sign-out | Admin "force sign-out" or a user password change → `token_version + 1` | Old cookies are invalidated immediately; no server-side session table needed |
| Banning | After an admin ban, **login is rejected outright** (with the reason attached); browsing still works while logged out | The other kind of ban is by anonymous ID (`forum_bans`) |
| Nickname and avatar | Displays the username; the avatar derives a hue from the username plus its first character (no external assets, no upload needed) | `forum_avatar()` |
| Profile page | `?v=u&id=N` public profile: bio, join date, thread/post/likes-received counts, recent threads and replies | `?v=me` is the account holder's own settings page |
| Likes | Each account may like each post at most once, and may undo it | `forum_likes` unique key + redundant counter field |
| Self-moderation | Users may delete their own threads/replies (soft hide, preserving post continuity and the moderation record) | Requires being logged in as the author |
| Anonymous posting | Posting works while logged out, signed "Anonymous xxxxxxxx" (first 8 characters of the install hash, not reversible) | Backward compatible with old data: an empty `user_id` means anonymous |

**The first account to register automatically becomes an administrator** (so a single operator can use the site immediately after setting it up); every account registered afterwards is a regular user.

## 3. Security and abuse prevention

- **XSS**: rendering works as "escape everything first, then apply a tiny Markdown subset" (fenced code blocks, `行内代码`,
  **bold**, *italic*, > quotes, links, line breaks); raw HTML is never allowed through under any circumstances; titles and nicknames
  go through `strip_tags` first and are then length-limited (title 4–80, body 4–8000).
- **CSP**: `script-src 'nonce-…'` (random per request), so pages contain **no inline event attributes** — delete confirmations,
  dropdown navigation and the like are all handled by nonce-carrying scripts.
- **CSRF**: the hidden field `csrf = HMAC('csrf|' + 安装代号)` is validated before anything is written (the ban check runs before it,
  so a banned user does not receive a misleading `badcsrf`).
- **Duplicate submissions**: every write operation is POST → 302 redirect (PRG), so refreshing does not repost.
- **Rate limiting**: the same ID cannot start threads within 20 seconds or post replies within 15 seconds; 6 threads/hour and
  40 replies/hour, plus a per-IP cap (`forum_rate` takes effect across processes).
- **Response headers**: `X-Frame-Options: DENY`, `Content-Security-Policy: default-src 'none'`,
  `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`.

---

## 4. Admin console (`admin.php`, server-side only)

- **Design system**: a single set of CSS tokens (dark by default, switching to light with the system), sticky top bar + sticky section navigation
  (whichever section you scroll into lights up its chip), consistent styling for cards/tables/collapsible areas/pill labels, and narrow-screen adaptation.
- **All existing features retained**: run-log list and filtering, log details, statistics by firmware/device model, visitor source map
  (Tianditu/OSM toggle), country and region distribution, announcement management (edits `announcements.json` directly, so the app needs no release),
  issue reports, abnormal-behavior auditing.
- **Forum moderation (new `#forum` section)**:
  - Overview: thread count / post count / new today / hidden / ban count
  - Filtering: search by title or install ID, filter by All/Normal/Hidden/Locked/Pinned, pagination
  - Thread actions: pin, lock, hide, delete (including replies)
  - Per-post moderation: open a thread to see every post (hidden ones included); hide/restore/delete a single post, or ban that ID outright
  - Ban list: view and lift; a manual ban also writes an `abuse_events` record
  - **User management (`#users` collapsible area)**: account list (search by username, filter by All/Banned/Admin),
    ban and unban (with reason), promote to admin / demote to regular user, **force sign-out** (increments `token_version`),
    delete account (its threads and replies remain as anonymous, so no discussion history is lost)
- All moderation actions are POST + PRG, and results appear as a banner at the top of `#forum`.

---

## 5. Self-hosting checklist

```
rms24_api/
├── forum_gate.php      # 口令闸门（接口）
├── forum.php           # 讨论区页面
├── forum_db.php        # 数据层与建表
├── forum_secret.php    # 口令哈希 + hmac_key（600，勿入库）
├── db_secret.php       # 数据库凭据（600，勿入库）
├── announce.php        # 公告接口
├── announcements.json  # 公告内容（后台可改）
└── admin.php           # 管理台（本仓库不含：内含数据库凭据与管理令牌）
```

Nothing needs to change on the app side: `Forum.kt` only calls `forum_gate.php` and opens the returned URL,
so switching the forum engine or layout does not affect the client.

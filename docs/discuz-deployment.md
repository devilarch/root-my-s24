# Forum migration to Discuz! X3.5 (2026-11-22)

The in-house forum formerly in `rms24_api/` (`forum.php` + `forum_db.php`) has been replaced with **Discuz! X3.5**.
The app's "Forum" entry point is unchanged and still exchanges a ticket through `forum_gate.php`, except the ticket now feeds Discuz single sign-on.

## Deployment location

| Item | Value |
|---|---|
| Forum URL | `https://blog.nanoturtle.cn/forum/` |
| Admin panel | `https://blog.nanoturtle.cn/forum/admin.php` |
| Code | Discuz X3.5 (gitee `Discuz/DiscuzX` tag `20250205`) |
| Database | Reuses the `rootmys24` database with table prefix `cdb_` (coexisting with the existing `forum_*` / `run_logs`) |
| PHP | 8.2.35 (bt panel `/www/server/php/82`) |
| Web server | nginx + the existing `ntblog.cn.conf`, no new vhost / certificate (`blog.nanoturtle.cn` is already in the SAN) |

## Automated installation (no browser)

The Discuz installer runs in steps, with the final page pulling AJAX via JS; here it is emulated with a script:

1. `GET /forum/install/` → accept the license → environment check → "Fresh installation (with UCenter Server)"
2. Fill in `dbinfo[*]` + `admininfo[*]` and submit (form fields are in `install/include/install_var.php`)
3. Extract `allinfo` (base64-serialized installation parameters) from the returned page, then call
   `index.php?method=do_db_init` → `do_db_data_init` → `do_db_ext_info` (`ext_info`) in order
4. When finished, move `install/` and `uc_server/install/` out of the web root (backup in `ntblog_cn/_dz_install_backup`)

## PHP 8.2 compatibility patch

In X3.5, this line in `source/function/function_core.php`:

```php
$havedomain = implode('', $_G['setting']['domain']['app']);
```

makes PHP 8 throw a `TypeError` when `domain.app` is a string (causing a site-wide 503 / System Error, and on first
visit a notice page with `forumstatus=0`). It has been changed to `is_array(...) ? implode(...) : (string)...`.

## Data migration

The old forum's dataset is tiny (1 user / 2 threads / 4 posts), imported with a one-off script:

- `forum_users` → `cdb_common_member` (username `NanoTurtle`, uid=4), with
  `cdb_rms24_map` recording `install_hash → uid` (`a4c0ffab5939` and `f3f66cdfe483` both point to it)
- `forum_threads`/`forum_posts` → `cdb_forum_thread`/`cdb_forum_post` (board fid=2 "General Discussion";
  X3.5's `forum_post` **does not use an auto-increment primary key**, so pid must first be inserted into `forum_post_tableid` and then read back with `lastInsertId()`)
- Post Markdown is escaped as plain text + `nl2br()` (Discuz does not render Markdown)

## App single sign-on (SSO)

```
App → POST rms24_api/forum_gate.php（口令）→ {url: /forum/sso.php?t=<票据>}
浏览器 → /forum/sso.php?t=…
         ├─ 验签（HMAC，payload={exp,i}，与旧方案同一套）
         ├─ install(`i`) → cdb_rms24_map → uid；没有就建 Discuz 会员 rms_<前6位>
         └─ Discuz setloginstatus() 写 auth cookie → 302 回 /forum/
```

Every variable in `forum/sso.php` uses the `rms_` prefix/constants: Discuz's includes create variables such as
`$install` and `$username` in the same scope, which we already tripped over once (a member name ended up as `rms_`).

The old in-house forum code remains at `/rms24_api/forum.php` (not deleted) as a rollback/archive.

## Operations notes

- The initial admin account is `admin`, with the password set during deployment; **change it in the admin panel immediately after going live**
- Forum settings (board name, timezone +8, `forumstatus=1`, `regstatus=1`) have been written to `cdb_common_setting`
- Discuz runs `SET sql_mode=''` when connecting to MySQL; when editing data manually with PDO you must also run `SET SESSION sql_mode=''` first,
  otherwise columns without a default such as `common_member_profile.bio` raise error 1364

## CSS not loading (`style__common.css` 404)

After installation the home page opens but all styling is lost, and the HTML references `data/cache/style__common.css` (STYLEID empty).
Root cause: the Discuz caches in `data/sysdata/` were not fully built (we only ran the installer's final AJAX chain as far as `ext_info`),
so `loadcache('style_default')` returns nothing → `define('STYLEID', '')` → the CSS filename is missing the `1`.

Fix (run a full cache build once in the forum root):

```php
define('IN_DISCUZ', true);
define('DISCUZ_ROOT', '/www/wwwroot/ntblog_cn/forum/');
$_SERVER['HTTP_HOST']='blog.nanoturtle.cn';
$_SERVER['REQUEST_URI']='/forum/'; $_SERVER['SCRIPT_NAME']='/forum/index.php';
require DISCUZ_ROOT.'source/class/class_core.php';
$discuz = C::app(); $discuz->init();
require_once libfile('function/cache');
updatecache();          // 空参 = 全量，别只传 'setting'
```

Afterwards the HTML references `data/cache/style_1_common.css`, and `data/cache/style_1_*.css` is generated live by the templates and returns 200.

> Note that the cache directory is `data/sysdata/` (not `data/cache/`), so do not clear the wrong one.

# RootMyS24 Privacy Policy

Updated: 2026-11-07 · Author: NanoTurtle · Applies to: `cn.nanoturtle.rootmys9280`

---

## 0x00 First of all

RootMyS24 is a temporary root tool. It is not here to collect your data.

I am a student myself, and I do not have the energy for user profiling. I wrote this mainly because the app uploads run logs to a server I set up myself, and that server records the IP, so I should spell the matter out.

---

## 0x01 What I get

Only **if you allow it** does the app send any of this out:

- **Run log**: the whole process of one root attempt, including firmware, kernel, the payload used, the status of every step and any errors
- **Device info**: model, device codename, Android version, SDK, app version, package name, APK signing certificate hash
- **Install ID**: a UUID generated at random on first launch and stored on the device. Not the IMEI, not the serial number, not the Android ID, and it cannot follow you to other apps
- **Network metadata**: IP address, User-Agent, request time. The server records these automatically

**What I never touch**: contacts, SMS, call logs, photo files, location, IMEI, serial number, advertising ID, accounts. There is no ad or analytics SDK in the app.

---

## 0x02 How logs are shared

You are asked once on first launch; after that you can change it at any time in **Settings → Privacy → Log sharing**:

- **Always**: upload automatically after every run
- **Manual** (default): ask you after every run
- **Never**: keep it on the device only, no network

The default is "Manual" — nothing is uploaded secretly.

---

## 0x03 What I use it for

1. See which step your root failed at, on which model and which kernel
2. Support new models and firmware
3. Compute the success rate, and see whether the payload and the flow need changing
4. Rate limiting on the server, to stop abuse

That is all, nothing more. No selling, no advertising, no profiling.

---

## 0x04 What I never do

- Never use this data for advertising
- Never sell it to third parties
- Never put raw logs, IPs, cities or install IDs on a public page

Public charts carry aggregate data only: counts, model distribution, success rate and the like.

---

## 0x05 IP address

The server records the IP of each request, which is what every website does. It is used for two things only: rate limiting (to stop people from hammering the API) and aggregate regional statistics (for example "which country has the most users").

The IP is never made public and is never used for anything else.

---

## 0x06 Storage and deletion

Logs are stored on the server I set up myself (`blog.nanoturtle.cn`), and **there is currently no automatic cleanup mechanism**, so they are kept for diagnostics and statistics.

If you want your own logs deleted:

- Open Settings → Privacy, where your install ID is shown
- Find me on [GitHub Issues](https://github.com/NanoTurtle1145/root-my-s24/issues) and send me the install ID
- I will delete the matching records by hand

Clearing app data resets the install ID, so earlier logs can no longer be linked to your phone.

---

## 0x07 What the permissions are for

| Permission | What it is for |
|---|---|
| `INTERNET` / `ACCESS_NETWORK_STATE` | Checking for updates, uploading logs when you allow it |
| `POST_NOTIFICATIONS` | Showing the progress of the root flow |
| `WAKE_LOCK` | Staying awake while it runs, so it does not fall asleep midway |
| `REQUEST_INSTALL_PACKAGES` | Installing the KernelSU manager, installing updates |
| `QUERY_ALL_PACKAGES` | Checking whether KernelSU, Shizuku and similar components are installed |
| `FOREGROUND_SERVICE` | The root flow runs in a foreground service |

---

## 0x08 Third parties

- **GitHub**: checking for updates and downloading Releases, governed by GitHub's own privacy policy
- **Shizuku**: local authorization to execute shell commands, no data uploaded
- Apart from the above and legal requirements, nothing is given to any third party

---

## 0x09 Your rights

- Turn off log upload and clear local logs
- Clear app data to reset the install ID
- Ask me to delete the logs on the server

---

## 0x0A Changes and contact details

Policy changes will be posted on GitHub and the blog, with a notice in the app as well. Continued use means you accept the new version.

- GitHub: <https://github.com/NanoTurtle1145/root-my-s24/issues>
- Blog: <https://blog.nanoturtle.cn>

---

NanoTurtle,2026/11/07

# v3.6.2

This release centres on the stability of the 98260 engine: filling in the pit where "a soft reboot turns into a hard reboot" and making "one attempt per boot" a hard rule.

## 0x00 Safe unlink

After 98260 succeeds it parks, with the process holding the victim's stale `timerqueue_node`. Previously, whenever a soft reboot happened
(the parked process being killed by system), init took over reaping the zombie, `cleanup_posix_cputimers()` walked a node on an already-freed page,
and the kernel panicked outright → what you saw as a "hard reboot".

Now, before parking it:
1. records the `k_itimer` of every held victim
2. uses the exploit's own physrw to read `it_signal` and zero the **three CPU-clock
   timerqueue tree roots** (rb_root + rb_leftmost) in the victim's `signal_struct`
3. afterwards, even if the parked process dies and the zombie is reaped, the walk sees an empty tree and no second unlink happens

The offsets are calibrated from the EZIF 6.1.162 kernel BTF, not guessed:

| Field | Offset |
|---|---|
| `k_itimer.it_signal` | 0x60 |
| `signal_struct.posix_cputimers` | 0x120 |
| `posix_cputimer_base` stride / `tqhead` | 0x18 / +0x8 |
| Three tree roots | sig + 0x128 / 0x140 / 0x158 |

There is a range check before reading: if an offset is off it is skipped and no memory is written.

## 0x01 Only once per boot (enforced)

Real-world pitfall: running 98260 several times within the same boot session leaves the kernel state dirty, and the exploit then panics
outright mid-plant (the log stops at plant1, not even reaching parking). The App now records the attempt result for this boot:
- already attempted in this boot and not successful → block it directly with the prompt "please reboot first"
- successful → allow it, no repeated prompt

## 0x02 The 3.2.5 path confirmed working

Confirmed on a real device (SM-S9280 EZIF):
- 3.2.5 + ephemeral: root works normally
- a soft reboot no longer becomes a hard reboot
- after a soft reboot, Vector / Zygisk modules load normally

EZIF still defaults to 3.2.5.

## 0x03 3.3.0

3.3.0 now does exactly one thing: use a fake `am` to block ksud's "open the manager automatically".
**It no longer moves `/data/adb/modules`** —— doing that in the previous release skipped KSU's module stage, so
Vector/Zygisk would never load within that boot (the root cause of the 3.2.5 path working and 3.3.0 not).

The cost: 3.3.0's late-load now runs the stage normally, and Vector/Zygisk restarts system_server itself (one framework restart).
3.3.0 remains an experimental tier: its stock multi-KMI module occasionally causes a system_server crash loop on EZIF → RescueParty → whole-device reboot.

## 0x04 Other

- The engine is called "98260 UAF" consistently in logs and on the home page (SamTimer is only an implementation reference, not the vulnerability name)
- SM-S921E DZIF added to the model table (issue #33, 98260 + 3.2.5 verified on a real device)

NanoTurtle,2026/11/08

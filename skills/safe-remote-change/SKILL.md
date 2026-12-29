---
name: safe-remote-change
description: Change network, firewall, SSH, VPN or DNS settings, or restart hosts, on hard-to-reach remote machines without losing access, using automatic undo timers.
---

# Safe remote change

Goal: if the change goes wrong, or the connection drops halfway, the machine recovers without anyone visiting it.

This does not replace approval. Show the user the exact commands, the undo and what could break, then wait for their go-ahead.
Follow stricter rules in the repo or the user's instructions, including "no network changes on this host".

## 1. Before touching anything
- **How am I connected?** Find the interface, route and VPN this session uses (`ip route get <my-ip>`, `tailscale status`). If the
  change touches any of them, treat a lockout as likely.
- **What is the second way in?** Another host on the LAN, a hypervisor console, a VPN and the LAN side by side. Test it now. If there
  is none, tell the user before going on.
- **What else depends on it?** Check for active users, and for services that share its network, DNS or storage.
- **Save the current state** to a file on the host: the config file, `ip addr`, `ip route`, `sysctl <key>`.
- **What will a restart change?** Containers and services pick up new values when they start. For an LXC, check DNS
  (`pct config <id>`): without its own `nameserver` it copies the host's, which may not work inside it.

## 2. Prefer changes that undo themselves
- Add beside, don't replace: a second interface, a new route for one address, a new port. Keep the working path as it is.
- Change the running state first (`ip`, `sysctl -w`, `nmcli con clone --temporary`) and save it to disk only once proven. Until
  then a reboot is also an undo.
- Validate before loading: `sshd -t`, `nft -c -f`, `visudo -c`, `netplan try`, `--check --diff`.

## 3. Set the undo first
As root, on a systemd host:

    systemd-run --unit=undo-NAME --on-active=300 --timer-property=AccuracySec=1s /bin/sh -c 'UNDO COMMANDS'
    systemctl list-timers undo-NAME.timer      # confirm that it is waiting
    systemctl stop undo-NAME.timer             # cancel, after verifying the change

- It runs outside the SSH session, so it survives a dropped connection. **It does not survive a reboot**, so it can't protect a
  change already saved to disk if the machine reboots.
- Without `AccuracySec`, it can fire up to a minute late.
- Use full paths, and make each undo command safe to run twice. Join them with `;`, not `&&`, so one failure doesn't stop the rest.
- Run the undo commands once by hand first if that is harmless. An untested undo is a guess.
- Allow enough time to verify, usually 5 minutes. To extend it, set a second timer before cancelling the first.

## 4. Change one thing, then verify from outside
- Open a **new** connection. The existing one can keep working after new ones are blocked.
- Check the thing you changed, the second way in, DNS, and the services from step 1.
- Not what you expected? Undo first, then investigate. Don't stack a second fix on a broken state.

## 5. Finish
- Verified and wanted: save it to disk (through the repo's Ansible or similar if there is one), then cancel the timer, then check
  again. If saving goes wrong, the timer is still there.
- Temporary: undo it yourself, then cancel the timer.
- Look for leftovers: interfaces, routes, profiles, ports, timers, saved credentials. Compare with the saved state.
- Report what changed, what was put back, how to undo it, and what wasn't tested. Surviving a reboot is the usual gap.

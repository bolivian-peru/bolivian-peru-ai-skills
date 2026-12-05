# Checks

Owns: every command the skill runs, its pass condition, and the fix it may offer.
Load when: running the scan or offering a fix.

## Scan (read-only, no sudo)

| Id | Checks | Command | Pass when |
|---|---|---|---|
| C1 | macOS version | `sw_vers` | recorded; compared with C2 |
| C2 | Pending updates | `softwareupdate -l` | "No new software available" |
| C3 | Disk encryption | `fdesetup status` | "FileVault is On." |
| C4 | Firewall | `/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate` | State = 1 or 2 |
| C5 | Stealth mode | `/usr/libexec/ApplicationFirewall/socketfilterfw --getstealthmode` | "on" |
| C6 | Gatekeeper | `spctl --status` | "assessments enabled" |
| C7 | System Integrity Protection | `csrutil status` | "enabled" |
| C8 | Sealed system volume | `csrutil authenticated-root status` | "enabled" |
| C9 | Automatic update checks | `defaults read /Library/Preferences/com.apple.SoftwareUpdate AutomaticCheckEnabled` | 1, or key absent on current macOS (default on): then `unknown`, confirm in System Settings |
| C10 | Security responses | `defaults read /Library/Preferences/com.apple.SoftwareUpdate CriticalUpdateInstall` | 1 |
| C11 | Guest account | `sysadminctl -guestAccount status` | "disabled" |
| C12 | Screen lock | `sysadminctl -screenLock status` | "immediate" or a delay of 300 seconds or less |
| C13 | Remote login and sharing | `launchctl print-disabled system` (lines for `com.openssh.sshd`, `com.apple.screensharing`, `com.apple.smbd`) | each `disabled`, or the user confirms it is needed |
| C14 | Listening ports | `lsof -iTCP -sTCP:LISTEN -nP` | every listener belongs to an app the user recognises |
| C15 | Launch items | `ls -l ~/Library/LaunchAgents /Library/LaunchAgents /Library/LaunchDaemons`, then `codesign -dv --verbose=2 <program>` for each program path | every item is signed and recognised |
| C16 | Admin accounts | `dscl . -read /Groups/admin GroupMembership` | recorded; more than `root` plus one user is `attention` |
| C17 | SSH permissions | `ls -ld ~/.ssh; ls -l ~/.ssh` | folder `drwx------`; private keys `-rw-------`. Names and modes only, never contents (R4) |
| C18 | Management | `profiles status -type enrollment` | recorded; enrolled means report-only |
| C19 | Backups | `tmutil destinationinfo` | at least one destination; otherwise ask whether another backup exists |

`systemsetup -getremotelogin` needs administrator rights, so the scan uses C13 instead.

## Fixes (each needs its own yes; the user types sudo commands)

| For | Command or action | Undo |
|---|---|---|
| C2 | System Settings, General, Software Update. The user starts the install: it restarts the Mac. | none needed |
| C3 | System Settings, Privacy & Security, FileVault. The user turns it on and stores the recovery key. | same pane |
| C4 | `sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setglobalstate on` | `--setglobalstate off` |
| C5 | `sudo /usr/libexec/ApplicationFirewall/socketfilterfw --setstealthmode on` | `--setstealthmode off` |
| C6 | `sudo spctl --master-enable` (recent macOS asks for confirmation in System Settings) | not offered (R8) |
| C9, C10 | `sudo softwareupdate --schedule on`; `sudo defaults write /Library/Preferences/com.apple.SoftwareUpdate CriticalUpdateInstall -bool true` | the same keys with `off` / `false` |
| C11 | `sudo sysadminctl -guestAccount off` | `-guestAccount on` |
| C12 | System Settings, Lock Screen. The user sets it. | same pane |
| C13 | System Settings, General, Sharing: the user turns off what is not needed. | same pane |
| C17 | `chmod 700 ~/.ssh; chmod 600 ~/.ssh/<private key file>` | previous mode from the scan evidence |

Not fixed by this skill: C7 and C8 (changed only from Recovery), C14, C15, C16, C19. They are reported with what to ask a person.

## Sources

Read on 2026-12-05.

- Apple Platform Security guide and the man pages of `fdesetup`, `spctl`, `csrutil`, `softwareupdate`, `sysadminctl`, `socketfilterfw`, `profiles`, `tmutil`.
- NIST macOS Security Compliance Project: github.com/usnistgov/macos_security (baselines and rule ids; the authority for organisations).
- macOS Security and Privacy Guide: github.com/drduh/macOS-Security-and-Privacy-Guide (MIT).
- Tools named when a deeper look is wanted (not installed by this skill): Lynis (github.com/CISOfy/lynis), Pareto Security (github.com/ParetoSecurity/pareto-mac), KnockKnock and LuLu (objective-see.org), osquery (github.com/osquery/osquery), Santa (github.com/northpolesec/santa).

## Open points

- Fix commands have no forward test on record; `spctl --master-enable` and the software update keys changed behaviour across macOS versions.
- C9 reads `unknown` on macOS 26.3 because the key is absent when the default applies.
- Intel Macs and macOS before 14 are untested.
- No check yet for browser extensions, configuration profiles' contents or Lockdown Mode.

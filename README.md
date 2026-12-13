# cachyOS

Personal configuration for a CachyOS desktop running Hyprland on Wayland. The repository holds dotfiles, user services, a few system level files, a Docker Compose media stack, and notes on problems that were diagnosed and fixed on this machine.

## System

| Component | Details |
|-----------|---------|
| Distribution | CachyOS (Arch based, rolling release) |
| Compositor | Hyprland on Wayland |
| Bar | A Quickshell dock (Waybar is kept but no longer started) |
| Launcher | Walker (with the Elephant data provider) |
| Notifications | The Quickshell dock (Mako is kept but no longer started) |
| Terminal | Kitty |
| Shell | Fish (Zsh configuration is also kept) |
| CPU | AMD Ryzen 7 5800X3D |
| GPU | NVIDIA RTX 4080 |
| Monitor | 2560x1440 at 360 Hz |

## Layout

Each top level directory is a [GNU Stow](https://www.gnu.org/software/stow/) package that mirrors the home directory. For example, `hypr/.config/hypr/hyprland.lua` is linked to `~/.config/hypr/hyprland.lua`.

| Package | Contents |
|---------|----------|
| `applications` | Desktop entries for Chromium web apps and custom launchers |
| `btop` | btop configuration |
| `chromium-ext` | Unpacked Chromium extension loaded by the Jira web app profile |
| `chromium-wa-ext` | Unpacked Chromium extension loaded by the WhatsApp web app profile |
| `elephant` | Elephant provider settings for the walker launcher (recently used applications first) |
| `environment` | Session environment variables (`environment.d`) for input methods and gaming |
| `fish` | Fish configuration and functions |
| `gtk`, `qt`, `nwg-look` | GTK, Qt and Kvantum theming |
| `hypr` | Hyprland configuration, window rules and helper scripts |
| `kitty` | Kitty terminal configuration |
| `mako` | Notification daemon configuration, unused since the dock shows notifications |
| `scripts` | Standalone scripts, linked to `~/scripts` |
| `shell` | Zsh configuration, Git configuration and XCompose rules |
| `systemd` | User services and timers |
| `walker` | Walker launcher configuration and the `arcade` theme (from PortShelf, on the waybar background) |
| `waybar` | Waybar configuration, styles and custom modules, unused since the dock replaced it |
| `wireplumber` | Audio policy overrides (Bluetooth: no headset roles, larger output buffer) |
| `pipewire` | PipeWire overrides (a larger minimum buffer for pulse clients such as games and Discord) |

The following directories are not Stow packages:

| Directory | Purpose |
|-----------|---------|
| `system` | Files installed as root under `/etc` and `/usr/local/bin`, such as pacman hooks, tmpfiles rules and systemd units. They are copied into place manually. |
| `media-stack` | Docker Compose definition for the self hosted media stack. See `media-stack/Media-Stack/README.md`. |
| `MD` | Documentation, troubleshooting guides and a dated history of fixes in `MD/history`. |

## Installation

Install Stow and link the packages you need from the repository root:

```bash
paru -S stow
cd ~/projects/cachyOS
stow -t ~ hypr kitty fish walker elephant systemd
```

System files under `system` must be copied with root privileges, for example:

```bash
sudo install -Dm644 system/etc/tmpfiles.d/x11.conf /etc/tmpfiles.d/x11.conf
```

After linking user units, reload systemd and enable the timers that are required:

```bash
systemctl --user daemon-reload
systemctl --user enable --now arr-stall-requeue.timer
```

The launcher needs `walker` from the CachyOS repositories and Elephant with its providers from the AUR:

```bash
paru -S walker elephant-bin elephant-desktopapplications-bin elephant-calc-bin elephant-clipboard-bin elephant-providerlist-bin
```

Hyprland starts `elephant.service` and `walker.service` at login, so they do not need to be enabled.

## Secrets

Credentials are never committed. Files named `.env` are ignored by Git, and each component that needs secrets reads them from a local `.env` file:

| File | Used by | Template |
|------|---------|----------|
| `scripts/scripts/.env` | `arr-stall-requeue.service` | `scripts/scripts/.env.example` |
| `media-stack/Media-Stack/.env` | Docker Compose (VPN and tunnel credentials) | Variables referenced in `docker-compose.yml` |
| `~/.config/tracker-upload/config.json` | `scripts/scripts/tracker-upload.py` (tracker, image host, TMDB and qBittorrent keys) | The header of the script |

Restrict the permissions of these files with `chmod 600`.

## Notes

The `MD` directory documents recurring issues and their solutions, including Hyprland crashes, the Waybar system tray, NTFS mounts, PAM lockouts and the media stack. Entries in `MD/history` record the symptoms, the root cause and the fix for each incident.

### CPU undervolt (5800X3D)

Curve Optimizer -20 on all cores at boot (-30 froze the machine at idle
with the screen off after ~10 h, 2026-12-13), through the `ryzen_smu` module (AUR
`ryzen_smu-dkms-git`) and [svenlange2/Ryzen-5800x3d-linux-undervolting](https://github.com/svenlange2/Ryzen-5800x3d-linux-undervolting)'s `ruv.py`:

```bash
sudo install -Dm644 ruv.py /usr/local/lib/ryzen-undervolt/ruv.py   # from that repo
sudo install -Dm644 system/etc/modules-load.d/ryzen_smu.conf /etc/modules-load.d/ryzen_smu.conf
sudo install -Dm644 system/etc/systemd/system/ryzen-undervolt.service /etc/systemd/system/ryzen-undervolt.service
sudo systemctl enable --now ryzen-undervolt
```

### Swappiness 30 with zram

cachyos-settings' udev rule sets `vm.swappiness=150` whenever `zram0` is initialised,
after `sysctl.d` has run, so a sysctl drop-in alone does not stick. Override the rule
with one of the same name:

```bash
sudo install -Dm644 system/etc/udev/rules.d/30-zram.rules /etc/udev/rules.d/30-zram.rules
sudo sysctl vm.swappiness=30
```

# AuraLock - Windows Hello for Linux.

Howdy was too large for my taste and it was missing out on the features I wanted for my laptop, specifically the ability to walk away from my laptop, for it to auto turn off, then come back and it automatically recognizes me and it signs back in. It was one of the features I used on Windows that prevented me from originally switching to Linux in the first place, but now it is made and working! 

So far the System has only been tested on CachyOS with my Ideapad Pro5i which uses an Intel Meteor Lake processor as well as KDE Plasma 6 Wayland.

It uses **YuNet face detection** to see whether you are there, **`swayidle`** to notice that you are idle, **KDE's display power control** and **`ydotool`** to wake the screen, and [**LinuxCamPAM**](https://github.com/Vladush/LinuxCamPAM) to recognize your face and sign you in.

**Contents:** [Features](#features) · [Requirements](#requirements) · [Installation](#installation) · [Everyday use](#everyday-use) · [Troubleshooting](#troubleshooting) · [Updating and removing](#updating-and-removing) · [What has been done so far](#what-has-been-done-so-far) · [Roadmap](#planned-future-roadmap) · [Security](#security-statement)

---

## Features
- **Walk-away locking:** after 45 seconds without input, the camera checks whether you are still there. If not, the session locks and the screen turns off.
- **Wake on approach:** while the screen is locked, the camera looks for a face every couple of seconds and wakes the screen when it sees one. Any face wakes the screen. Only yours unlocks it.
- **Face unlock:** LinuxCamPAM checks you with the infrared and color cameras, on the KDE lock screen and in `sudo`.
- **Your password always works:** typing it never has to wait for the camera, once you have done steps 4 and 5 below.
- **Privacy shutter:** if your camera reports that its shutter is closed, face unlock goes straight to your password and walk-away locking pauses.
- **Stays out of the way:** walk-away locking is skipped while something blocks sleep, such as a playing video.

---

## Requirements
- **Desktop:** KDE Plasma 6 on Wayland. Step 4 was tested on Plasma 6.8.
- **System:** an Arch-based distribution for the steps below. Elsewhere, install LinuxCamPAM with [its own instructions](https://github.com/Vladush/LinuxCamPAM#readme), which leaves out the patch from step 1.
- **Camera:** a color camera. An infrared camera is strongly recommended, because it is much harder to fool with a photo.
- **LinuxCamPAM is required**, even if you only want walk-away locking. AuraLock uses its face detection model, and without it the screen would lock every time you are idle.

*Note: I plan to add more device and hardware support over time*

---

## Installation

Do the steps in order, as your normal user. Steps 4 and 5 change how you sign in, so keep a second terminal open with `sudo -s` running until you have tested them. That way you can undo a mistake.

First install the tools and get the code:

```bash
sudo pacman -Syu
sudo pacman -S --needed base-devel git python-opencv swayidle ydotool qt6-tools libkscreen glib2 v4l-utils
git clone https://github.com/CozyCozmic/AuraLock.git
cd AuraLock
```

### 1. Install LinuxCamPAM

```bash
cd packaging/linuxcampam
makepkg -s
sudo pacman -U linuxcampam-*.pkg.tar.zst
cd ../..
```

This is LinuxCamPAM's own [Arch recipe](https://github.com/Vladush/LinuxCamPAM#arch-linux-build-community-add-on) plus one patch, described [below](#the-linuxcampam-patch). It compiles its own OpenCV, so it takes a few minutes, and a system OpenCV update cannot break face unlock.

- **If you already have LinuxCamPAM**, back up its settings first: `sudo cp -a /etc/linuxcampam/config.ini /root/linuxcampam-config.bak`.
- **If pacman says the model files already exist**, an older setup downloaded them. Add `--overwrite '/usr/share/linuxcampam/models/*'` to the `pacman -U` command.

### 2. Set up the cameras

If you have an infrared camera, its light usually has to be switched on by [`linux-enable-ir-emitter`](https://github.com/EmixamPP/linux-enable-ir-emitter). Install it from the AUR, link it to where LinuxCamPAM looks for it, and let it find the setting for your camera:

```bash
sudo ln -s /usr/bin/linux-enable-ir-emitter /usr/local/bin/linux-enable-ir-emitter
linux-enable-ir-emitter configure
```

LinuxCamPAM runs as root and needs its own copy of that setting:

```bash
sudo install -Dm600 ~/.config/linux-enable-ir-emitter.toml /root/.config/linux-enable-ir-emitter.toml
```

Then let LinuxCamPAM find your cameras, and start it:

```bash
sudo linuxcampam-setup-config
sudo systemctl enable --now linuxcampam
```

If the setup offers to download the emitter tool, answer no. Its installer uses `apt-get`, which Arch does not have.

### 3. Add your face

```bash
sudo linuxcampam add $USER
linuxcampam test $USER
```

Go on only when the test prints `HW_OK | AUTH_SUCCESS`. If it does not, see [Troubleshooting](#troubleshooting).

### 4. Face unlock on the KDE lock screen

KDE can run face unlock as a service of its own, `kde-face`, next to the password. That way your password never waits for the camera.

1. Create `/etc/pam.d/kde-face` (for example with `sudo nano /etc/pam.d/kde-face`):
   ```
   #%PAM-1.0
   auth        required      pam_linuxcampam.so
   account     include       system-auth
   password    required      pam_deny.so
   session     include       system-auth
   ```
2. In `/etc/linuxcampam/config.ini`, under `[Security]`, let that service look without waiting for Enter:
   ```ini
   confirmation_exempt_services = kde-face
   ```
   If the line already exists, add `kde-face` to it. Do not add `sudo`.
3. If `/etc/pam.d/kde` exists and has a `pam_linuxcampam.so` line from an older setup, back the file up and delete that line. Leave the others, which check your password.
4. Turn it on for your user:
   ```bash
   kwriteconfig6 --file kscreenlockerrc --group Authenticators --key Face true
   ```

Lock the screen. Test your password first, then your face. KDE's own lock screen has a button for each method. Starting the camera by itself, and stopping it when you type, needs a lock screen theme that does so. AuraLock does not include one yet.

### 5. Face unlock in sudo (optional)

```bash
sudo cp -a /etc/pam.d/sudo /root/pam-sudo.bak
```

Add this as the first `auth` line in `/etc/pam.d/sudo`, above the existing ones:

```
auth        [success=done default=ignore] pam_linuxcampam.so
```

Test it in a new terminal with `sudo -k; sudo true`. It asks you to press Enter for your face or type your password:

| You do this | What happens |
|---|---|
| Type your password | The camera stays off |
| Press only Enter | One face check |
| Press Enter, but you are not recognized or the camera is covered | It asks for your password |

`sudo` must **not** be listed in `confirmation_exempt_services`. If it is, the camera runs before the prompt appears, and `sudo` drops what you type in the meantime. The rest of your password then counts as a wrong one, and three of those lock your account for a while.

### 6. Install AuraLock

```bash
sudo usermod -aG input $USER             # lets ydotool wake the screen
systemctl --user enable --now ydotool
./install.sh
```

Run `install.sh` without `sudo`. It copies three scripts to `~/.local/bin` and starts two services for your user. Log out and back in once, so that the new group applies.

### 7. Check that it works

```bash
systemctl --user status walkaway-idle wake-watcher ydotool
~/.local/bin/check-presence.py; echo "result: $?"      # in fish, use $status
```

| Result | Meaning |
|---|---|
| `0` | It sees a face, so it would not lock |
| `1` | It sees nobody, so it would lock |
| `3` | The privacy shutter is closed, so it would not lock |

Then leave the laptop alone for a minute with nobody in view. It should lock and turn the screen off, and wake when you come back.

---

## Everyday use
- **Password:** just type it. On KDE's own lock screen, choose the password method first if the face method is selected.
- **Privacy shutter closed:** the camera still starts for a moment, because some cameras report the shutter only while they run. Then your password is asked for, and it does not count as a failed attempt. Walk-away locking is paused, so **lock the screen yourself** when you leave.
- **Failed face checks** do not count toward your account's lockout. LinuxCamPAM has its own limit: after five misses in a row it pauses face unlock for five minutes. Your password still works.
- **Changing the 45 seconds:** edit `timeout 45` in `~/.config/systemd/user/walkaway-idle.service`, then run `systemctl --user daemon-reload` and `systemctl --user restart walkaway-idle`. Running `install.sh` again resets it.
- **Pausing AuraLock:** `systemctl --user stop walkaway-idle wake-watcher`. It starts again at the next sign-in.

---

## Troubleshooting

**Where to look**

```bash
journalctl -u linuxcampam -b               # face checks: scores, "Too dark", "Camera covered"
journalctl --user -u wake-watcher -b       # failed wake commands
journalctl --user -u walkaway-idle -b
```

**"Could not connect to service".** LinuxCamPAM needs a few seconds after it starts. Try again.

**It locks while you are sitting there.** Run `~/.local/bin/check-presence.py` as in step 7. If it keeps giving `1`, the wrong camera may be in use or the room may be too dark. The scripts look for the IdeaPad's color camera first and otherwise use the first camera on your system. To choose another, set `RGB_CAM` near the top of `check-presence.py` and `wake-watcher.py` to its path from `/dev/v4l/by-path/`, then run `./install.sh` again.

**The privacy shutter is not noticed.** Not every camera reports it. Close the shutter, open the camera in any app, and run this at the same time. It should say 1:

```bash
v4l2-ctl -d /dev/video0 --get-ctrl privacy
```

**The infrared camera never sees your face.** If the log says `Camera ir NO_FACE_DETECTED` while the color camera matches, the infrared light is probably off.

On the IdeaPad Pro 5 16IMH9 (Chicony `04f2:b7e8`), `linux-enable-ir-emitter` 7.0.0 tries the right setting but reports a failure. The setting lights the emitter on every other frame, which LinuxCamPAM handles. Save this as `~/.config/linux-enable-ir-emitter.toml`, using your own infrared camera's path from `/dev/v4l/by-path/`:

```toml
[["/dev/v4l/by-path/pci-0000:00:14.0-usb-0:8:1.2-video-index0".savelist]]
unit = 14
selector = 6
control = [1, 3, 2, 0, 0, 0, 0, 0, 0]
```

**These values are for this camera only. Do not write them to a different model.** Then copy the file for root as in step 2, and run `sudo systemctl restart linuxcampam`.

---

## Updating and removing

**Update AuraLock:** run `git pull`, then `./install.sh`. If `packaging/linuxcampam` changed, repeat step 1. The official `linuxcampam-git` package does not have the patch, so installing it replaces this version.

**Remove it:**

1. Remove the `pam_linuxcampam.so` line from `/etc/pam.d/sudo`, and delete `/etc/pam.d/kde-face`. Check that `sudo` still accepts your password in a new terminal.
2. Turn off KDE's face method:
   ```bash
   kwriteconfig6 --file kscreenlockerrc --group Authenticators --key Face false
   ```
3. Remove AuraLock:
   ```bash
   systemctl --user disable --now walkaway-idle wake-watcher
   rm ~/.local/bin/{check-presence.py,walkaway-handler.sh,wake-watcher.py}
   rm ~/.config/systemd/user/{walkaway-idle,wake-watcher}.service
   systemctl --user daemon-reload
   ```
4. Only then remove LinuxCamPAM: `sudo pacman -R linuxcampam`.

---

## What has been done so far

| Part | Files | What it does |
|---|---|---|
| Walk-away lock | `systemd/walkaway-idle.service`, `bin/walkaway-handler.sh`, `bin/check-presence.py` | Checks for a face after 45 idle seconds, then locks and turns off the screen |
| Wake on approach | `systemd/wake-watcher.service`, `bin/wake-watcher.py` | Looks for a face while locked, then wakes the screen |
| Face unlock | `packaging/linuxcampam` | LinuxCamPAM with a faster, more reliable capture |
| Installer | `install.sh` | Copies the scripts and starts the services |
| Tests | `tests/test_auralock.py` | Run them with `python3 -m unittest discover -s tests` |

The [changelog](CHANGELOG.md) lists every change.

### The LinuxCamPAM patch

`packaging/linuxcampam/fast-capture.patch` changes when and how pictures are taken. The face matching, its thresholds and the camera policy stay the same.

- **Infrared:** it uses the first steady frames instead of throwing away ten. If the light drops out, it is triggered again, up to three times in total. No face is compared until there is a lit picture, so this is still one attempt.
- **Color:** it stops waiting once exposure is steady, and waits up to five frames longer while the picture is still getting brighter. Right after the infrared camera the color picture starts dark, and LinuxCamPAM skips it when it is too dark.
- **Privacy shutter:** a closed shutter ends the check without counting a failed attempt.
- **Time limit:** 5 seconds instead of 3. The old limit could reject a face that had already matched on infrared.

### Results on the IdeaPad Pro 5 16IMH9

This is the only laptop it has been tested on. In a dim room, infrared capture went from about 1.5 to 0.7 seconds, or up to 1.8 when the light had to be triggered again. A whole unlock took about 3.4 seconds before the patch, and 2.0 to 3.2 with it. The color camera was still too dark in some unlocks, and infrared alone decided those.

---

## Planned Future Roadmap
- **Exponential Back-Off Polling:** Scale down camera check frequency over time (e.g., from every 1.5s to every 60s after 10 minutes) to preserve laptop battery when away for extended periods.
- **Hardware Sensor Fallback & Auto-Detection:** Automatically detect and bind to Intel ISH Human Presence Sensors (HPD) as Tier 1, falling back to the YuNet camera poller for unsupported hardware.
- **Configuration GUI & Toggles:** A native settings panel (PyQt/Kirigami) to adjust idle timeouts, toggle features, and manage polling intervals via a `config.json` file.
- **Visual Sign-In Animation:** Implement a custom on-screen graphical overlay (resembling a Windows Hello or Face ID scanning ring) during biometric authentication.
- **Universal Linux Packaging:** Bundle the system into a standalone app/package deployable across major Linux distros.

---

## Security Statement
- This program is susceptible to Frame Interception / Spoofing: The Camera Poller processes raw RGB/IR frames via the OpenCV, but as a result physical printouts or high-def photos held up to the camera could theoretically trigger false positives if proper liveness detection isn't enforced. By default when configured with LinuxCamPAM the IR camera must always recognize the User. The RGB camera must agree too, unless its picture is too dark, in which case LinuxCamPAM skips it and IR alone decides. Nonetheless this is an issue.
- Session State Hijacking: AuraLock relies on standard qdbus6 and loginctl signals to lock and unlock. A malicious script could gain access to your user bus and simulate user activity. However because the system does run inside your isolated user-space session context, standard Linux user permission boundaries protect AuraLock from cross-user attacks.

TLDR: DO NOT use AuraLock as your only login system on your computer & please use it at your own risk.

---

## AI Statement
I want to be completely honest with how this project was conceived and the tools I used. Howdy and authFace did not have the specific Wake-on-approach & Hands-Free Walk-Away Locking which I enjoyed on my Windows Laptop before migrating to Linux. At the time of making this project, I did not have the understanding, nor the knowledge on how to build this myself based on the little amount of resources I found at the time. 

I used Gemini 4.0 Argon to conceptualize and gather information on my system. It helped me find all the drivers, hubs, and sensors I couldn't find myself. Then I used Gemini 3.5 Flash and Gemini 3.5 Flash lite to build out the alpha version of this program. As I continue working on this project over time I will update this section with how every portion of this project was created and how much AI was used in the process.

Claude Code (Claude Opus 5.6) was used for the work after the alpha: the service and wake fixes, the privacy shutter support, the LinuxCamPAM patch and package, the tests, and the installation guide in this README. I tested the results on my own laptop.

# Changelog

## Unreleased

### Fixed
- The screen wakes on approach again. Both services now start with the graphical session. Before, the wake watcher could start first, and `kscreen-doctor` crashed without a display.
- Failed wake commands are logged. See them with `journalctl --user -u wake-watcher`.
- The scripts and services no longer contain a hardcoded home folder.
- `install.sh` restarts the services, so an update takes effect at once, and removes the old service links.
- The clone URL in the README works.
- `install.sh` says that LinuxCamPAM is required. Before, it said that locking and waking work without it.
- The README's security statement now says that LinuxCamPAM skips the RGB camera when its picture is too dark, so IR alone can unlock.

### Added
- `packaging/linuxcampam`: LinuxCamPAM's own Arch recipe with one added patch: faster infrared capture, recovery when the IR emitter drops out, a color camera that waits longer while its picture is still getting brighter, a stop when the privacy shutter is closed, and a 5 second time limit. Tested on one laptop.
- Walk-away locking is skipped while something blocks sleep, such as a playing video.
- Walk-away locking is skipped while the camera's privacy shutter is closed, if the camera reports it. AuraLock cannot see whether you left, so lock the screen yourself or use KDE's own timer.
- README steps for face unlock in `sudo` that let you type a password instead.
- README steps for an IR camera that never sees your face, with the setting for the IdeaPad Pro 5 16IMH9.
- Tests: `python3 -m unittest discover -s tests`.
- README steps for moving the camera to KDE's `kde-face` service, so a password never waits for a face check.
- A README that covers the whole installation in order, everyday use, troubleshooting, removal, and what each part does.
- This changelog.

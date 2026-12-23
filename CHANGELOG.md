# Changelog

## Unreleased

### Fixed
- The screen wakes on approach again. Both services now start with the graphical session. Before, the wake watcher could start first, and `kscreen-doctor` crashed without a display.
- Failed wake commands are logged. See them with `journalctl --user -u wake-watcher`.
- The scripts and services no longer contain a hardcoded home folder.
- `install.sh` restarts the services, so an update takes effect at once, and removes the old service links.
- The clone URL in the README works.
- The README's security statement now says that LinuxCamPAM skips the RGB camera when its picture is too dark, so IR alone can unlock.

### Added
- `packaging/linuxcampam`: an Arch package of LinuxCamPAM with faster infrared capture, recovery when the IR emitter drops out, and a color camera that waits until its picture is bright enough. Tested on one laptop.
- Walk-away locking is skipped while something blocks sleep, such as a playing video.
- README steps for an IR camera that never sees your face, with the setting for the IdeaPad Pro 5 16IMH9.
- Tests: `python3 -m unittest discover -s tests`.
- README steps for moving the camera to KDE's `kde-face` service, so a password never waits for a face check.
- This changelog.

# zwift-click

Lets Zwift Click controllers shift and steer in MyWhoosh on Linux, including under Proton.
One Python script: it reads the controllers over Bluetooth and acts as a keyboard and mouse.

## Requirements

- BlueZ, Python 3.11+ and `dbus_next` (Fedora: `sudo dnf install python3-dbus-next`)
- write access to `/dev/uinput`, which Steam's udev rules give the logged-in user

## Install

    git clone https://github.com/BBergle/zwift-click.git

There is nothing to build; run the script from there.

## Use

Start it with the game. In Steam: MyWhoosh > Properties > Launch Options:

    /path/to/zwift-click %command%

If there are launch options already, keep them after `%command%`, e.g. `/path/to/zwift-click %command% run`.

Or run `./zwift-click` in a terminal and stop it with Ctrl+C. It prints every button press.

Press a button on each controller to wake it. Don't pair it in the desktop's Bluetooth settings,
and close Zwift and Zwift Companion, since a controller talks to one app at a time.
The keys go to the focused window, so MyWhoosh has to be in front.

| Button | Key | MyWhoosh |
|---|---|---|
| + | K | shift up |
| − | I | shift down |
| Z / Y | A / D | steer left / right while held |
| arrows | mouse pointer | move around the menus; speeds up while held |
| A | left mouse button | click; hold it to drag |
| B | Esc | back |

MyWhoosh has no keyboard shortcuts for its menus, hence the mouse. For shifting, turn on virtual
shifting in MyWhoosh's settings. If the game hangs while loading, turn off the Steam overlay for it.

Change buttons with `--map`, e.g. `--map y=1 --map left=a --map right=d`. See `--help` for the names.
`--debug` prints every packet received.

## Which controllers

Tested with both sides of a Click v2 on firmware 1.2.0, on Fedora with KDE. The v1 is untested.

- **Click (v1)**: firmware 1.1.0 or later.
- **Click v2, right (Y Z A B +)**: works without Zwift. On its own, add `--map b=i` to shift down with B.
  It falls asleep after a minute without a press, so the script restarts it after 45 idle seconds.
  It is away for a few seconds each time. `--idle-restart 0` turns this off; the first press
  after a pause then only wakes it.
- **Click v2, left (arrows, −)**: Zwift locks this one. Its buttons stop after about a minute unless
  it was connected in the Zwift app within the last day or so (no subscription needed).

## Test

    python3 test_zwift_click.py

## Credits and license

Protocol details come from the BikeControl, Swift Click and zwiftplay projects.
MIT license. Not affiliated with Zwift or MyWhoosh.

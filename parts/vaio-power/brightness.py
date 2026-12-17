from pathlib import Path
import subprocess
from gi.repository import Gio, GLib

saved = Path(__file__).with_name("ac-brightness")
panel = Path("/sys/class/backlight/intel_backlight")
previous = None


def update(*args):
    global previous
    battery = proxy.get_cached_property("OnBattery")
    if battery is None or battery.unpack() == previous:
        return
    on_battery = battery.unpack()
    if on_battery and not saved.exists():
        saved.write_text((panel / "brightness").read_text())
    if on_battery or saved.exists():
        target = "55%" if on_battery else str(int(saved.read_text()))
        subprocess.run(["brightnessctl", "-d", panel.name, "set", target], check=True)
        if not on_battery:
            saved.unlink()
    previous = on_battery


if __name__ == "__main__":
    proxy = Gio.DBusProxy.new_for_bus_sync(
        Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None,
        "org.freedesktop.UPower", "/org/freedesktop/UPower",
        "org.freedesktop.UPower", None)
    proxy.connect("g-properties-changed", update)
    update()
    GLib.MainLoop().run()

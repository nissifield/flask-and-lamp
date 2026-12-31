#!/bin/sh
# Run from the checkout root as a regular user with rootless Podman.
set -eu
test "$(id -u)" -ne 0
test "$(podman --remote=false info --format '{{.Host.Security.Rootless}}')" = true
unset WAYLAND_DISPLAY DBUS_SESSION_BUS_ADDRESS
export GDK_BACKEND=x11
for test in ubuntu_installer fedora_installer desktop_offline usb_compatibility free_sources_test desktop_lifecycle desktop_interrupt; do
    /usr/bin/python3 -B "tests/$test.py"
done
xvfb-run -a --server-args="-screen 0 1024x768x24 -nolisten tcp" \
    /usr/bin/python3 -B tests/desktop_folder_privacy.py
for scale in 1 2; do
    GDK_SCALE=$scale xvfb-run -a --server-args="-screen 0 800x600x24 -nolisten tcp" \
        /usr/bin/python3 -B tests/desktop_resources.py
    GDK_SCALE=$scale xvfb-run -a --server-args="-screen 0 1366x768x24 -nolisten tcp" \
        /usr/bin/python3 -B tests/desktop_ui.py
    GDK_SCALE=$scale xvfb-run -a --server-args="-screen 0 1024x768x24 -nolisten tcp" \
        /usr/bin/python3 -B tests/desktop_recovery_layout.py
    GDK_SCALE=$scale xvfb-run -a --server-args="-screen 0 1024x768x24 -nolisten tcp" \
        /usr/bin/python3 -B tests/office_desktop.py
    GDK_SCALE=$scale xvfb-run -a --server-args="-screen 0 800x600x24 -nolisten tcp" \
        /usr/bin/python3 -B tests/desktop_devices.py
done
xvfb-run -a --server-args="-screen 0 1366x768x24 -nolisten tcp" \
    /usr/bin/python3 -B tests/recovery_ui_test.py
for test in desktop_coach check_download usb_guide desktop_tools; do
    "${BROWSER_PYTHON:-python3}" -B "tests/$test.py"
done

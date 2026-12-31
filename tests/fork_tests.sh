# SPDX-License-Identifier: MPL-2.0
# LOOM-8 Control's own tests (the fork's), run by tests/run_tests.sh with its run(), $PY, $CC, $B and $OUT, once the
# simulator is built. The companion app's: (cd clients/android && ./gradlew testDebugUnitTest :shared:iosSimulatorArm64Test)
run controller "$PY" tests/host/controller_test.py
run controller-ble sh -c "$CC -O2 -Wall -Wextra -Ibase/include -Ibase/bt/ble -Ibase/device -o $OUT/controller_ble_test \
    tests/host/controller_ble_test.c && $OUT/controller_ble_test"
# the companion app's screen mirror against the FM-1's screen (its core is built with clang: clients/mirror/build.py)
if command -v clang >/dev/null; then run mirror "$PY" tests/mirror/run.py; fi
if command -v node >/dev/null; then run installer-page node tests/host/installer_page_test.mjs; fi

# SPDX-License-Identifier: Apache-2.0
board_runner_args(esp32 "--esp-flash-size=16MB")
board_runner_args(esp32 "--esp-flash-mode=qio")
board_runner_args(esp32 "--esp-flash-freq=80m")
include(${ZEPHYR_BASE}/boards/common/esp32.board.cmake)

# Rockchip RK3566 quad core 4GB RAM 32GB eMMC, V1.2 only
BOARD_NAME="KICKPI K11C V12"
BOARD_VENDOR="kickpi"
BOARD_MAINTAINER=""
BOARDFAMILY="rk35xx"
BOOT_SOC="rk3566"
BOOTCONFIG="none"
BOOT_SCENARIO="spl-blobs"
KERNEL_TARGET="vendor"
KERNEL_TEST_TARGET="vendor"
FULL_DESKTOP="yes"
BOOT_LOGO="desktop"
BOOT_FDT_FILE="rockchip/rk3566-kickpi-k11c-v12.dtb"
IMAGE_PARTITION_TABLE="gpt"

function late_family_config__k11c_binary_kernel() {
    declare -g KERNELSOURCE=none BOOTCONFIG=none OFFSET=16
}

# KICKPI K11C V1.2 · Armbian Resolute Plasma

目标硬件为 RK3566、4 GB RAM、32 GB eMMC。仅适用于 V1.2。测试镜像须在备用板验证冷启动、显示、外设和升级恢复后才可用于生产。

## 生产候选 RC2

固定 Armbian 官方 v26.11 发布分支提交 9785444db509fd962d4588a518bfba08038b840e。使用 BETA=no 和框架默认版本 26.11.0-trunk，保留 Armbian-unofficial 和社区板型。保留 Ubuntu 26.04 Plasma 和官方 6.1.172 vendor 内核，更新至 BSP 0.1.1 正式版。默认使用 KICKPI K11C V12 原厂 DTB，保留 dtb-xq-v1 接口，产品维护服务另行安装。成品 Ubuntu Ports 使用 CERNET MirrorZ 动态列表，Armbian 使用 CERNET 镜像，configng 使用官方 HTTPS stable 源。构建机独立选择下载源。候选镜像未经过实机验收。

## GitHub Actions 构建

选择 [K11C V12 stable production candidate](../../actions/workflows/image.yml) 并手动运行。修改主分支中的板型、制镜脚本或镜像工作流也会构建。另一个 rootfs pilot 仅用于参考环境探测，不包含 K11C 启动链。

1. 原生 ARM64 Runner 从固定的 [Armbian 源码](https://github.com/armbian/build/tree/9785444db509fd962d4588a518bfba08038b840e) 制作 Ubuntu 26.04 KDE Plasma mid 环境。使用独立的 kickpi-k11c-v12 板型、rk35xx 家族与 vendor 分支。
2. 以 SHA-256 校验 Armbian 官方 26.11.6 三件套，安装 6.1.172-vendor-rk35xx、V12 DTB、Maxio 和 SeekWave DKMS、无线固件、RK809 配置与内核钩子。为避免自动覆盖，测试版暂时 hold 内核三件套。采用正式 BSP 0.1.1 的八个原始 ARM64 DEB，校验摘要、包元数据和最终镜像安装版本。包含升级、试启动与回退服务。新装 172 没有本机 115 快照，不能直接回退到 115。Ubuntu 软件包与 Armbian 用户空间仍可更新。软件源和容器未完全冻结。
3. 检查 GPT、单 ext4 分区、根 UUID、专用 DTB、内核及 initrd。输出 .img.zst、包清单及 SHA256SUMS。Actions 附件保留 7 天。先验证压缩包摘要，解压后再验证 IMG 摘要。可用 Python 及 dissect.extfs 3.15 执行 `python verify-image.py <path.img>`。
4. [KICKPI 烧录说明](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/) 中的 RKDevTool USB 模式需要配套 armbian.cfg 和 MiniLoaderAll_rk3566.bin。Loader 选择 MiniLoader，Image 选择解压的整盘 IMG。烧录将覆盖目标存储。不得向其他硬件版本写入此文件。

## 原厂材料来源

[首次完整构建](https://github.com/tomssy/KICKPI-K11C-V12-Armbian-Action/actions/runs/50739248970) 使用提交 485d1c4。成品系统标识 Armbian-unofficial 27.02.0-trunk，Ubuntu 26.04，内核包 26.11.6。整盘长度 9495904256 字节，SHA-256 为 `e0c5eb96e0fc49630c331aa65e4317b9fe65ebe51252a4352c82f4d7e1aee427`。本次镜像和压缩包均已下载复核，未做板端启动验证。该摘要仅对应本次产物。

首启测试请断网。镜像带有构建期 OpenSSH 主机密钥，Armbian 首启配置 OPENSSHD_REGENERATE_HOST_KEYS=true。确认每台设备已生成不同的新主机密钥之后再联网。首次配置完成后应由首启流程启用 SDDM。批量部署前还需验证设备身份、扩容、外设、升级及回退。

原厂文件 `Armbian-unofficial_25.11.0-trunk_Kickpi-k11c-v12_noble_vendor_6.1.115_gnome_desktop_2026071810.img`，SHA-256 为 `8e6cf968cec5b86ba168c3d6c69921e5b77672042cc6be581a23d1bc3584faab`。所有使用的原厂文件见 vendor.sha256。

原厂 /usr/lib/linux-u-boot-vendor-kickpi-k11c-v12/u-boot-rockchip.bin 与原盘偏移 32768 起 9540608 字节完全一致。内含 DDR v1.21、SPL、U-Boot 2025.04，FIT 位于整盘 8 MiB。新盘独立生成 GPT，根分区起点 16 MiB，复用单个组合引导文件。USB MiniLoader 不写入这个位置。未复制原始 GPT、根 UUID 或原厂用户目录。

板级驱动源及其修改在 ethernet 和 wifi 中，许可见各源文件及 wifi/swt6621s/COPYING、COPYRIGHT。

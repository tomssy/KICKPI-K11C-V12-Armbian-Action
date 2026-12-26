# KICKPI K11C V1.2 · Armbian Resolute Plasma

目标硬件为 RK3566、4 GB RAM、32 GB eMMC。仅适用于 V1.2。测试镜像须在备用板验证冷启动、显示、外设和升级恢复后才可用于生产。

## BSP 0.1.3 与设备树选择

在 [制镜工作流](../../actions/workflows/image.yml) 选择 Run workflow 和参数 `dtb`。主分支相关文件的推送也按默认值构建。一次运行只构建一种配置。

| dtb | BSP | 用途 |
|---|---|---|
| `fan-50`（默认） | 0.1.3 | 继承 `display-opp`，加入 GPIO0_D6 两档风扇及内核 50°C 主动散热 |
| `display-opp` | 0.1.2 | 单屏，启用 VOP 调频，修正显示资源、RK809 与视频解码复位，关闭板载 CSI，保留 USB 摄像头和编解码设备 |
| `factory` | 0.1.1 | 使用原厂板级 DTB 和匹配的校验、升级钩子 |

新版从 [BSP 0.1.3 Release](../../releases/tag/k11c-bsp-0.1.3) 取三个更新包，复用原有五包。每组八包由独立清单和固定 SHA-256 校验。两个自维护配置另存原厂副本。三种配置都从 `rockchip/rk3566-kickpi-k11c-v12.dtb` 启动，保持 KICKPI 型号并保留 dtb-xq-v1 接口。产品维护服务单独安装。DTB 和钩子按同版选用。

BSP 已正式发布，镜像为构建产物，未经烧写验证。单屏显示和音频试用通过，休眠不在目标范围。HDMI 热插拔或冷启动仍可能记录 DDC 失败，外屏亮度探测可能触发 I²C-3 超时。RGA2 需要可寻址的缓冲区。

## GitHub Actions 构建

固定 Armbian 官方 v26.11 提交，根文件系统构建使用 Debian [mmdebstrap upstream/1.7.0](https://salsa.debian.org/debian/mmdebstrap/-/commit/1a704a9dbdd06dcca05f265a3453324333ee181a)，替代原站浮动 main 分支。使用 BETA=no 和框架默认版本 26.11.0-trunk，保留 Armbian-unofficial 和社区板型。Ubuntu Ports 使用 CERNET MirrorZ 动态列表，Armbian 使用 CERNET 镜像，configng 使用官方 HTTPS stable 源。新镜像中的 ubuntu.sources 和 armbian.sources 均为 root:root 0644 普通文件。构建机独立选择下载源。

Armbian 和 configng 源的 `Signed-By` 均指向 `/usr/share/keyrings/armbian-archive-keyring.gpg`。构建和离线核验固定框架附带的[官方密钥环](https://github.com/armbian/build/blob/9785444db509fd962d4588a518bfba08038b840e/config/armbian.key)的摘要，要求文件为 root:root 0644，并保留 `armbian.gpg` 兼容链接。密钥环只含当前 Armbian Repository Signing Key，主钥指纹为 `8CFA83D13EB2181EEF5843E41EB30FAF236099FE`。

1. 原生 ARM64 Runner 从固定的 [Armbian 源码](https://github.com/armbian/build/tree/9785444db509fd962d4588a518bfba08038b840e) 制作 Ubuntu 26.04 KDE Plasma mid 环境。使用独立的 kickpi-k11c-v12 板型、rk35xx 家族与 vendor 分支。
2. 以 SHA-256 校验 Armbian 官方 26.11.6 三件套，安装 6.1.172-vendor-rk35xx、V12 DTB、Maxio 和 SeekWave DKMS、无线固件、RK809 配置与内核钩子。为避免自动覆盖，测试版暂时 hold 内核三件套。按所选 BSP 安装八个 ARM64 DEB，校验摘要、包元数据和最终镜像安装版本。包含升级、试启动与回退服务。新装 172 没有本机 115 快照，不能直接回退到 115。Ubuntu 软件包与 Armbian 用户空间仍可更新。软件源和容器未完全冻结。
3. 检查 GPT、单 ext4 分区、根 UUID、专用 DTB、内核及 initrd。输出带版本和 DTB 名的 .img.zst、packages.txt、配置和树摘要 profile.txt、从镜像提取的 boot-config.txt 及 SHA256SUMS。Actions 附件保留 7 天。先验证压缩包摘要，解压后再验证 IMG 摘要。可用 Python 及 dissect.extfs 3.15 执行 `python verify-image.py <path.img> [fan-50|display-opp|factory]`。
4. [KICKPI 烧录说明](https://doc.kickpi.cn/Products/Rockchip-Image-Installing/RK356x-RK3588-Image-Installation/) 中的 RKDevTool USB 模式需要配套 armbian.cfg 和 MiniLoaderAll_rk3566.bin。Loader 选择 MiniLoader，Image 选择解压的整盘 IMG。烧录将覆盖目标存储。不得向其他硬件版本写入此文件。

## 原厂材料来源

[首次完整构建](https://github.com/tomssy/KICKPI-K11C-V12-Armbian-Action/actions/runs/50739248970) 使用提交 485d1c4。成品系统标识 Armbian-unofficial 27.02.0-trunk，Ubuntu 26.04，内核包 26.11.6。整盘长度 9495904256 字节，SHA-256 为 `e0c5eb96e0fc49630c331aa65e4317b9fe65ebe51252a4352c82f4d7e1aee427`。本次镜像和压缩包均已下载复核，未做板端启动验证。该摘要仅对应本次产物。

首启测试请断网。镜像带有构建期 OpenSSH 主机密钥，Armbian 首启配置 OPENSSHD_REGENERATE_HOST_KEYS=true。确认每台设备已生成不同的新主机密钥之后再联网。首次配置完成后应由首启流程启用 SDDM。批量部署前还需验证设备身份、扩容、外设、升级及回退。

原厂文件 `Armbian-unofficial_25.11.0-trunk_Kickpi-k11c-v12_noble_vendor_6.1.115_gnome_desktop_2026071810.img`，SHA-256 为 `8e6cf968cec5b86ba168c3d6c69921e5b77672042cc6be581a23d1bc3584faab`。所有使用的原厂文件见 vendor.sha256。

原厂 /usr/lib/linux-u-boot-vendor-kickpi-k11c-v12/u-boot-rockchip.bin 与原盘偏移 32768 起 9540608 字节完全一致。内含 DDR v1.21、SPL、U-Boot 2025.04，FIT 位于整盘 8 MiB。新盘独立生成 GPT，根分区起点 16 MiB，复用单个组合引导文件。USB MiniLoader 不写入这个位置。未复制原始 GPT、根 UUID 或原厂用户目录。

板级驱动源及其修改在 ethernet 和 wifi 中，许可见各源文件及 wifi/swt6621s/COPYING、COPYRIGHT。

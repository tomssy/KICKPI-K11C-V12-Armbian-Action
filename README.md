# KICKPI K11C V1.2 Armbian build

First stage of the RK3566 build for Ubuntu 26.04 Resolute and KDE Plasma.

Changes to the pilot workflow on main trigger resource checks and an ARM64 rootfs cache trial. Under Actions, select Run workflow to repeat just the probe or request the rootfs cache. Uploading the cache is optional, manual and public. Never supply credentials or private firmware.

This stage uses the Rock 5C as the reference ARM64 profile for the official Armbian rootfs command. It does not produce a bootable K11C image. Check the run summary for package coverage. A cache hit may skip compilation. The K11C board definition, boot chain, BSP integration and hardware qualification are separate stages.

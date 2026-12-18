MHGU-Overhaul 原版 PPTC 文件备份
==================================

本目录是最近一次重新生成兼容时，修改前的原版 4 个文件备份。
一键还原脚本（..\一键还原原版Overhaul文件.cmd）会读取本目录。

文件对应关系：
  subsdk1                  -> app\portable\mods\contents\0100770008dd8000\zz-native-dynamic-v1\exefs\subsdk1
  main.ips                 -> app\portable\mods\contents\0100770008dd8000\zz-native-dynamic-v1\exefs\FB08F1D20FD1204FE7070672777F869B00000000000000000000000000000000.ips
  release-candidate.json   -> host\release-candidate.json
  package-files.json       -> package-files.json

SHA-256：
  7cc0b2ea3ce78a2025a388afaf4aa28201754f7845c09419bb0e5975f3761cb2  subsdk1  (24832 bytes)
  8a0a029e390b2b698b120616c9932492b88b0922a2d42c35bf82b29d4de42c02  main.ips  (22103 bytes)
  188d9874105235e94a4f6104afe54120f60027c7e4a60ef61ece5ab74225c88e  release-candidate.json  (38053 bytes)
  4614d0460b2095801afc7c49644c78635f2823751c0b34baa6f74f215771d411  package-files.json  (196490 bytes)

注意：
- 这里只备份了上述 4 个 Overhaul PPTC 相关文件，不是整个 MHGU-Overhaul 目录。
- 还原脚本只写回这 4 个文件，不会改动 mhgu_damage_hud.nro、free_transmog.nro 或 cheats。
- 请勿直接删除本目录；还原脚本与重新生成脚本依赖它。

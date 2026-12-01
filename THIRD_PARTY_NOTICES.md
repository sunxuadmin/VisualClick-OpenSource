# Third-party components / 第三方声明

VisualClick 首版通过依赖开源组件实现二次开发，没有复制 OculiX 代码。原创部分采用根目录 MIT LICENSE；第三方组件保留各自许可，不因本项目许可而改变。

| 组件 | 固定版本 | 上游许可/依据 |
|---|---|---|
| OpenCV / opencv-python-headless | 4.12.0.88 | OpenCV Apache-2.0；Python 打包项目 MIT；wheel 中其他组件按其各自声明：[打包项目](https://github.com/opencv/opencv-python)、[OpenCV](https://opencv.org/license/) |
| NumPy | 2.0.2 | BSD-3-Clause，附带数值库单独许可：[LICENSE](https://github.com/numpy/numpy/blob/v2.0.2/LICENSE.txt) |
| Pillow | 11.3.0 | MIT-CMU / HPND 等历史声明：[LICENSE](https://github.com/python-pillow/Pillow/blob/11.3.0/LICENSE) |
| cryptography | 46.0.3 | Apache-2.0 或 BSD-3-Clause；包含 OpenSSL 等独立声明：[许可](https://github.com/pyca/cryptography/tree/46.0.3) |
| cffi / pycparser | 构建环境 SBOM 为准 | MIT / BSD；随发行依赖的 LICENSE 收录 |
| Python / Tcl / Tk | Windows CI Python 3.12 | Python Software Foundation / Tcl/Tk 许可；随安装环境收录 |
| PyInstaller | 6.16.0 | GPL-2.0-or-later + 允许打包应用分发的 bootloader exception：[许可](https://pyinstaller.org/en/stable/license.html) |
| Inno Setup 6 | Windows 构建机版本 | 独立 Inno Setup License；[上游](https://github.com/jrsoftware/issrc)，构建前确认适用条款 |

`tools/collect_licenses.py` 从实际 Windows 构建环境复制 LICENSE/COPYING/NOTICE 到安装目录 `THIRD_PARTY_LICENSES`，同时生成 `components.json` 记录版本和声明文件。包分发必须保留这些文件；它们比本简表更完整。wheel 可能包含 OpenBLAS、LAPACK、OpenSSL、图像编解码等传递组件，不能只看顶层许可。CI 若找不到任一直接打包依赖的声明即停止构建。

OculiX（MIT）、PyAutoGUI（BSD-3-Clause）仅比较，未作为交付依赖。尚未进行外部法律意见或完整供应链审计；没有宣称“所有依赖统一 MIT”。

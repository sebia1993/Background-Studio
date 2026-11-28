# Third-party notices / release review (candidate, not legal clearance)

Build versions are specified in `packaging/requirements-windows.txt`. Actual distribution metadata, available license texts and hashes are generated into `release-materials/` on the build machine. The installed environment inventory is deliberately broader than the frozen binary inventory. The actual bundled file list is recorded from the onedir candidate; the onefile hash is recorded separately. Neither is a complete dependency/license mapping.

| Component | Review focus / official resource |
|---|---|
| Python 3.12 | PSF license and bundled third-party notices: https://docs.python.org/3.12/license.html |
| PySide6 / Shiboken6 / Qt | LGPLv3/GPLv3 or commercial option; verify modules and corresponding source, notices and replace/relink rights, especially with onefile packaging: https://doc.qt.io/qtforpython-6.8/ ; https://www.qt.io/development/open-source-lgpl-obligations |
| Pillow | Review actual wheel's license and bundled image libraries: https://pillow.readthedocs.io/en/stable/about.html |
| NumPy | Review actual wheel license and bundled numerical libraries: https://numpy.org/doc/stable/license.html |
| PyInstaller | Review bootloader distribution exception and bundled dependencies: https://pyinstaller.org/en/stable/license.html |
| pytest / pytest-qt | Build-time only; verify not frozen into the application. |

Qt's open-source obligations include providing or validly offering corresponding library source and allowing users to run the application with a modified library as applicable. A link to the upstream repository and a list of licenses alone do not establish compliance. Onefile extraction is not assumed to meet replacement/relink obligations. If distribution requires a different method, retain the onedir package or provide an appropriate rebuild/relink package and instructions subject to review. The user has not authorized public publication or selected a product license; do not invent one or claim rights over the original JSX. No final license clearance is claimed.

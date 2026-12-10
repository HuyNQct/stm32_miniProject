import sys
import os
import stat
import PyQt6


def _ensure_qt_plugins_visible() -> None:
    qt_plugins_root = os.path.join(os.path.dirname(PyQt6.__file__), "Qt6", "plugins")
    if not os.path.isdir(qt_plugins_root):
        return

    if hasattr(os, "chflags") and hasattr(stat, "UF_HIDDEN"):
        for dirpath, dirnames, filenames in os.walk(qt_plugins_root):
            for entry in (*dirnames, *filenames):
                full_path = os.path.join(dirpath, entry)
                try:
                    st = os.stat(full_path)
                    if st.st_flags & stat.UF_HIDDEN:
                        os.chflags(full_path, st.st_flags & ~stat.UF_HIDDEN)
                except OSError:
                    pass

    if os.path.isdir(qt_plugins_root):
        os.environ.setdefault("QT_PLUGIN_PATH", qt_plugins_root)
    platforms_path = os.path.join(qt_plugins_root, "platforms")
    if os.path.isdir(platforms_path):
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = platforms_path


_ensure_qt_plugins_visible()

from PyQt6.QtWidgets import QApplication
from ui.main_window import MainWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
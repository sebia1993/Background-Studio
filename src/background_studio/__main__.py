"""Desktop entry point and opt-in frozen executable smoke test."""
import sys

def main():
    if "--self-check" in sys.argv:
        if len(sys.argv) != 3 or sys.argv[1] != "--self-check":
            return 2
        from background_studio.selfcheck import run_self_check
        return run_self_check(sys.argv[2])
    try:
        from PySide6.QtWidgets import QApplication
        from PySide6.QtCore import QTimer
        from background_studio.ui.main_window import MainWindow
    except ImportError as exc:
        print(f'Desktop dependencies unavailable: {exc}',file=sys.stderr); return 2
    app=QApplication(sys.argv); window=MainWindow(); window.show()
    if '--smoke-test' in sys.argv:
        app.setQuitOnLastWindowClosed(False)
        timer=QTimer(window); timer.setInterval(100)
        status=[None]
        def check():
            if status[0] is None and window.preview.image is not None and window.active_job is None:
                status[0]=0; window.close()
            if status[0] is not None and window.active_job is None and not window.isVisible():
                timer.stop(); app.exit(status[0])
        def timeout():
            if status[0] is None:
                status[0]=1; window.close()
        timer.timeout.connect(check); timer.start(); QTimer.singleShot(30000,timeout)
    return app.exec()

if __name__=='__main__':raise SystemExit(main())

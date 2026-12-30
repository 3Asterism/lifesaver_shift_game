"""《假如你今天在普通人救命值班》—— 桌面端启动入口。"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from src.models import PackData, ZoneSpec
from src.main_window import MainWindow


def _resolve_project_root() -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description="假如你今天在普通人救命值班")
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="启动后自动模拟交互并截取界面验收截图，然后正常退出（用于自动化测试）",
    )
    args = parser.parse_args()

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    root = _resolve_project_root()
    win = MainWindow(root)
    win.show()

    if args.smoke_test:
        out_base = Path.cwd() if getattr(sys, "frozen", False) else root
        out_dir = out_base / "assets_raw" / "smoke_shots"
        out_dir.mkdir(parents=True, exist_ok=True)

        def step1():
            win.grab().save(str(out_dir / "01_initial.png"))
            # 逐阶段演进测试：第1阶段只能点开本阶段线索0 -> 做第1步抉择 -> 才解锁第2阶段线索
            win._on_reveal_clue(0)
            QTimer.singleShot(350, step2)

        def step2():
            win.grab().save(str(out_dir / "02_stage1_clue.png"))
            # 做第1步选择（找 best 选项），推进到第2阶段并解锁第2阶段新线索
            c = win._get_case(win.current_case_id)
            best_idx = next(i for i, ch in enumerate(c.stages[0].choices) if ch.grade == "best")
            win._on_choose(best_idx)
            QTimer.singleShot(350, step3)

        def step3():
            win.grab().save(str(out_dir / "03_stage2_evolved.png"))
            # 点开第2阶段解锁的新线索并完成第2步抉择
            win._on_reveal_clue(0)
            c = win._get_case(win.current_case_id)
            best_idx = next(i for i, ch in enumerate(c.stages[1].choices) if ch.grade == "best")
            win._on_choose(best_idx)
            QTimer.singleShot(350, step4)

        def step4():
            win.grab().save(str(out_dir / "04_case_debrief.png"))
            # 从合并后的场景中找一个含 target_severity_key=='fatal' 的病例，
            # 构造单病例场景验证即刻死亡终止与纯白遗照卡（不再依赖具体源题库名）。
            fatal_case = None
            for p in win.packs:
                for c_obj in p.cases:
                    if any(ch.target_severity_key == "fatal" for ch in c_obj.stages[0].choices):
                        fatal_case = c_obj
                        break
                if fatal_case is not None:
                    break
            if fatal_case is None:
                print("[SMOKE TEST WARN] no fatal case found; skipping death termination step")
                QTimer.singleShot(150, step5)
                return
            smoke_pack = PackData(
                pack_id="smoke_fatal",
                title="烟雾测试 · 致命选项",
                subtitle="",
                difficulty="hard",
                shift_label="00:00 — 00:00",
                zones=[ZoneSpec(id=fatal_case.zone, name="测试区域")],
                cases=[fatal_case],
                source_path=Path(__file__).resolve().parent,
            )
            win._load_pack(smoke_pack, auto_start=True, randomize=False)
            win._activate_case(fatal_case.id, play_ring=False)
            c = win._get_case(fatal_case.id)
            fatal_idx = next(
                (i for i, ch in enumerate(c.stages[0].choices) if ch.target_severity_key == "fatal"),
                0,
            )
            win._on_choose(fatal_idx)
            QTimer.singleShot(350, step5)

        def step5():
            win.grab().save(str(out_dir / "05_fatal_death_termination.png"))
            print("[SMOKE TEST OK] Saved 5 screenshots to", out_dir)
            app.quit()

        QTimer.singleShot(500, step1)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

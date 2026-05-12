#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PyQt6-based post-experiment interview screen.

This file is intended to be launched from the existing Tkinter NASA-TLX app
as a separate process, so Tkinter and Qt event loops do not run in the same
Python process.

Expected save layout:
    /app/results/<proband>/post_experiment/step03_interview_YYYY-MM-DD_HH-MM-SS.csv

Run examples:
    python3 interview_pyqt6.py --proband TaroYamada --output-dir /app/results
    python3 interview_pyqt6.py --output-dir ./results
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


INTERVIEW_ITEMS: List[Tuple[str, str]] = [
    (
        "overall_difficulty",
        "4台同時の監視はどうでしたか？ 特に難しかった点や，疲れを感じたポイントはどこでしたか？",
    ),
    (
        "miss_delay_reason",
        "見逃し・反応遅れがあった場合，その場面でどうして危険に気づかなかった，または押せなかったと思いますか？",
    ),
    (
        "miss_delay_prompt",
        "深掘りメモ：他のダンプの画面を見ていて物理的に視界に入っていなかったですか？ それとも，見えてはいたけれど『まだ大丈夫だろう』と頭の中で補完（錯覚）してしまいましたか？",
    ),
    (
        "uiux",
        "システムのアラート（色やハイライト）や数秒先の予測軌跡は，危険に気づく助けになりましたか？ 逆に，画面が見づらくなったり邪魔に感じたりしたことはありましたか？",
    ),
    (
        "attention_resource",
        "システムがない時とある時で，画面の見方（視線の配り方）に違いはありましたか？",
    ),
    (
        "attention_resource_prompt",
        "深掘りメモ：システムがあることで，1台を凝視せずに他の画面全体を余裕を持って見渡せる感覚（注意資源の解放）はありましたか？",
    ),
    (
        "improvement_request",
        "実際の現場でこの監視システムを使うとしたら，もっとこうしてほしいという要望はありますか？",
    ),
]


@dataclass
class InterviewResult:
    proband_name: str
    answers: Dict[str, str]
    saved_path: Optional[Path] = None


def sanitize_filename(value: str) -> str:
    value = value.strip() or "unknown"
    value = re.sub(r"[\\/:*?\"<>|]", "_", value)
    value = re.sub(r"\s+", "_", value)
    return value


def timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def unique_csv_path(directory: Path, filename: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    candidate = directory / filename
    if not candidate.exists():
        return candidate

    stem = candidate.stem
    suffix = candidate.suffix
    counter = 2
    while True:
        candidate = directory / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def build_interview_csv_rows(result: InterviewResult) -> List[List[object]]:
    rows: List[List[object]] = [
        ["アンケート種別", "事後ヒアリング"],
        ["被験者名", result.proband_name],
        ["質問項目", "回答・メモ"],
    ]

    for item_id, question in INTERVIEW_ITEMS:
        rows.append([question, result.answers.get(item_id, "")])

    return rows


def write_rows_to_csv(path: Path, rows: List[List[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerows(rows)


class InterviewWindow(QWidget):
    def __init__(self, proband_name: str, output_dir: str = "") -> None:
        super().__init__()
        self.output_dir: Optional[Path] = Path(output_dir).expanduser().resolve() if output_dir else None
        self.text_edits: Dict[str, QTextEdit] = {}

        self.setWindowTitle("3. 事後ヒアリング")
        self.resize(980, 760)
        self.setMinimumSize(900, 680)

        self._build_ui(proband_name)

    def _build_ui(self, proband_name: str) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        title = QLabel("3. 事後ヒアリング（見逃し理由の定性分析）")
        title_font = QFont("Noto Sans CJK JP", 18)
        title_font.setBold(True)
        title.setFont(title_font)
        root.addWidget(title)

        info = QLabel(
            "対話形式で聞き取りながら，実験者がメモを入力してください．"
            "録音を併用する場合も，ここには要点を記録してください．"
        )
        info.setWordWrap(True)
        info.setFont(QFont("Noto Sans CJK JP", 11))
        root.addWidget(info)

        proband_row = QHBoxLayout()
        proband_label = QLabel("被験者名:")
        proband_label.setFont(QFont("Noto Sans CJK JP", 11))
        self.proband_edit = QLineEdit(proband_name)
        self.proband_edit.setFont(QFont("Noto Sans CJK JP", 11))
        self.proband_edit.setPlaceholderText("例: TaroYamada")
        proband_row.addWidget(proband_label)
        proband_row.addWidget(self.proband_edit, 1)
        root.addLayout(proband_row)

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setFrameShadow(QFrame.Shadow.Sunken)
        root.addWidget(line)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 10, 0)
        scroll_layout.setSpacing(12)

        for item_id, question in INTERVIEW_ITEMS:
            group = QGroupBox(question)
            group.setFont(QFont("Noto Sans CJK JP", 10))
            group_layout = QVBoxLayout(group)

            text = QTextEdit()
            text.setFont(QFont("Noto Sans CJK JP", 11))
            text.setAcceptRichText(False)
            text.setMinimumHeight(105)
            text.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            text.setPlaceholderText("ここに回答・メモを入力してください．")

            group_layout.addWidget(text)
            scroll_layout.addWidget(group)
            self.text_edits[item_id] = text

        scroll_layout.addStretch(1)
        scroll.setWidget(scroll_content)
        root.addWidget(scroll, 1)

        self.status_label = QLabel("")
        self.status_label.setFont(QFont("Noto Sans CJK JP", 10))
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        root.addWidget(self.status_label)

        button_row = QHBoxLayout()
        self.cancel_button = QPushButton("キャンセル")
        self.cancel_button.clicked.connect(self.close)
        self.save_button = QPushButton("保存して閉じる")
        self.save_button.clicked.connect(self.save_and_close)
        button_row.addWidget(self.cancel_button)
        button_row.addStretch(1)
        button_row.addWidget(self.save_button)
        root.addLayout(button_row)

    def _collect_result(self) -> InterviewResult:
        proband_name = self.proband_edit.text().strip()
        answers = {
            item_id: text.toPlainText().strip()
            for item_id, text in self.text_edits.items()
        }
        return InterviewResult(proband_name=proband_name, answers=answers)

    def _default_save_path(self, result: InterviewResult) -> Optional[Path]:
        if self.output_dir is None:
            return None

        directory = self.output_dir / sanitize_filename(result.proband_name) / "post_experiment"
        filename = f"step03_interview_{timestamp()}.csv"
        return unique_csv_path(directory, filename)

    def save_and_close(self) -> None:
        result = self._collect_result()
        if not result.proband_name:
            QMessageBox.warning(self, "入力エラー", "被験者名を入力してください．")
            return

        path = self._default_save_path(result)
        if path is None:
            selected, _ = QFileDialog.getSaveFileName(
                self,
                "事後ヒアリングCSVを保存",
                f"step03_interview_{timestamp()}.csv",
                "CSV files (*.csv);;All files (*.*)",
            )
            if not selected:
                return
            path = Path(selected)

        try:
            write_rows_to_csv(path, build_interview_csv_rows(result))
        except OSError as error:
            QMessageBox.critical(self, "保存エラー", f"事後ヒアリングの保存に失敗しました．\n{error}")
            return

        result.saved_path = path
        self.status_label.setText(f"保存済み: {path}")
        print(path, flush=True)
        self.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="PyQt6 post-experiment interview screen")
    parser.add_argument("--proband", default="", help="被験者名．例: --proband TaroYamada")
    parser.add_argument(
        "--output-dir",
        default="/app/results",
        help="結果CSVを保存するルートディレクトリ．Dockerでは通常 /app/results を指定します．",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    app = QApplication(sys.argv)
    app.setApplicationName("NASA-TLX Interview")

    window = InterviewWindow(proband_name=args.proband, output_dir=args.output_dir)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NASA-TLX + trust questionnaire desktop application.

Docker-oriented result layout:
    /app/results/<proband>/<condition>/step01_nasa_tlx_YYYYMMDD_HHMMSS.csv
    /app/results/<proband>/<condition>/step02_trust_survey_YYYYMMDD_HHMMSS.csv

Run examples:
    python3 nasa_tlx_tkinter_app.py
    python3 nasa_tlx_tkinter_app.py --proband TaroYamada
    python3 nasa_tlx_tkinter_app.py --proband TaroYamada --output-dir /app/results
"""

from __future__ import annotations

import argparse
import csv
import random
import re
import subprocess
import sys
import tkinter as tk
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional, Tuple


DEMANDS: List[Tuple[str, str]] = [
    ("mental", "精神的要求"),
    ("physical", "身体的要求"),
    ("temporal", "時間的切迫感"),
    ("performance", "作業達成度"),
    ("effort", "努力"),
    ("frustration", "不満度"),
]

TASKS: List[Tuple[str, str, str]] = [
    ("system_none", "システムなし", "without_system"),
    ("system_with", "システムあり", "with_system"),
]

DESCRIPTIONS: Dict[str, str] = {
    "mental": "4枚のモニター映像や地図を見て状況を把握し，異常がないか判断し続けるタスクにおいて，見る・考える・記憶する・判断するといった『知的・知覚的な活動』はどの程度必要でしたか？",
    "physical": "非常停止スイッチ（キーボード）に手を構え，咄嗟にボタンを押すといった『身体的な活動』はどの程度必要でしたか？",
    "temporal": "異常が発生してから手遅れになる（事故になる）までに対応しなければならないという『時間的な圧力（焦り）』や，作業のペースの速さをどの程度感じましたか？",
    "performance": "『異常を見逃さず，事故を未然に防ぐ』という目標に対して，自分自身のタスクの達成度（パフォーマンス）にどの程度満足していますか？",
    "effort": "上記の作業達成度を得るために，精神的・身体的にどれくらい一生懸命に（無理をして）頑張らなければなりませんでしたか？",
    "frustration": "監視作業中に，いらいら，不安，ストレス，不快な緊張感，または焦燥感をどの程度感じましたか？",
}

NASA_TLX_INSTRUCTION = (
    "これから6つの項目について，今回の監視タスク（4台のダンプの監視と非常停止判断）で"
    "どの程度負荷を感じたかをお答えください．\n\n"
    "『作業達成度』は，単に事故を防げたかではなく，『自分自身が納得できる働きができたか』"
    "という自己評価です．\n\n"
    "『努力』は，そのパフォーマンスを出すために『どれだけ無理をしたか，心身のエネルギーを"
    "すり減らしたか』という意味で捉えてください．"
)

TRUST_ITEMS: List[Tuple[str, str, str]] = [
    (
        "appropriate_trust",
        "適正な信頼",
        "今回の安全監視システム（予測軌跡やアラートの表示）は，異常を判断する上で正確であり，信頼できると感じた．",
    ),
    (
        "relief",
        "安心感・余裕",
        "システムが危険を知らせてくれると信じていたので，心に余裕を持って4台の監視を続けることができた．",
    ),
    (
        "overtrust",
        "過信のチェック",
        "システムのアラートや予測線に頼りすぎてしまい，自分自身の目でダンプの動きを直接確認する注意が疎かになったと感じる．",
    ),
    (
        "distrust",
        "不信のチェック",
        "システムの予測やアラートがなくても自分で気づけると思ったため，監視中にシステムからの表示はあまり参考にしなかった．",
    ),
    (
        "understandability",
        "理解度",
        "システムがなぜ『WARNING』や『EMERGENCY』を出したのか，その理由（予測された未来の軌跡）は直感的に理解しやすかった．",
    ),
]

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

LIKERT_LABELS: Dict[int, str] = {
    1: "1. 全くそう思わない",
    2: "2. あまりそう思わない",
    3: "3. どちらともいえない",
    4: "4. そう思う",
    5: "5. 非常にそう思う",
}


@dataclass
class Result:
    proband_name: str
    task_id: str
    task_name: str
    condition_dir: str
    method: str
    raw_tlx: bool
    ratings: List[int]
    weights: List[int]
    products: List[int]
    score_sum: int
    weight_sum: int
    score: float
    saved_path: Optional[Path] = None


@dataclass
class TrustSurveyResult:
    proband_name: str
    task_id: str
    task_name: str
    condition_dir: str
    answers: Dict[str, int]
    saved_path: Optional[Path] = None

@dataclass
class InterviewResult:
    proband_name: str
    answers: Dict[str, str]
    saved_path: Optional[Path] = None

@dataclass
class SessionState:
    proband_name: str = ""
    task_id: str = TASKS[0][0]
    task_name: str = TASKS[0][1]
    condition_dir: str = TASKS[0][2]
    raw_tlx: bool = False
    ratings: List[int] = field(default_factory=lambda: [50] * len(DEMANDS))
    weights: List[int] = field(default_factory=lambda: [0] * len(DEMANDS))
    pairwise_pairs: List[Tuple[int, int]] = field(default_factory=list)
    pairwise_index: int = 0
    current_result: Optional[Result] = None
    all_results: List[Result] = field(default_factory=list)
    trust_results: List[TrustSurveyResult] = field(default_factory=list)
    interview_results: List[InterviewResult] = field(default_factory=list)
    last_completed_task_name: str = ""


def sanitize_filename(value: str) -> str:
    value = value.strip() or "unknown"
    value = re.sub(r"[\\/:*?\"<>|]", "_", value)
    value = re.sub(r"\s+", "_", value)
    return value


def timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def get_task_info(task_label: str) -> Tuple[str, str, str]:
    for task_id, label, condition_dir in TASKS:
        if label == task_label:
            return task_id, label, condition_dir
    return TASKS[0]


def build_pairwise_pairs() -> List[Tuple[int, int]]:
    pairs: List[Tuple[int, int]] = []
    for i in range(len(DEMANDS)):
        for j in range(i + 1, len(DEMANDS)):
            pairs.append((i, j) if random.choice([True, False]) else (j, i))
    random.shuffle(pairs)
    return pairs


class NasaTlxApp(tk.Tk):
    def __init__(self, initial_proband: str = "", output_dir: str = "/app/results") -> None:
        super().__init__()
        self.title("NASA-TLX + 信頼性アンケート")
        self.geometry("980x920")
        self.minsize(900, 820)

        self.output_dir: Optional[Path] = Path(output_dir).expanduser().resolve() if output_dir else None
        self.state_data = SessionState(proband_name=initial_proband)

        self.main = ttk.Frame(self, padding=18)
        self.main.pack(fill=tk.BOTH, expand=True)

        self.frames: Dict[str, ttk.Frame] = {}
        self._build_frames()
        self.show_frame("overview")

    def _build_frames(self) -> None:
        self.frames["overview"] = self._build_overview_frame()
        self.frames["step1"] = self._build_step1_frame()
        self.frames["step2"] = self._build_step2_frame()
        self.frames["step3"] = self._build_step3_frame()
        self.frames["step4"] = self._build_step4_frame()
        self.frames["trust"] = self._build_trust_frame()
        self.frames["interview"] = self._build_interview_frame()

        for frame in self.frames.values():
            frame.grid(row=0, column=0, sticky="nsew")

        self.main.rowconfigure(0, weight=1)
        self.main.columnconfigure(0, weight=1)

    def show_frame(self, name: str) -> None:
        self.frames[name].tkraise()
        if name == "overview":
            self._refresh_overview()
        elif name == "step1":
            self._refresh_step1_status()
        elif name == "step3":
            self._refresh_pairwise()
        elif name == "step4":
            self._refresh_result_view()
        elif name == "trust":
            self._refresh_trust_header()
        elif name == "interview":
            self._refresh_interview_header()

    def _build_scroll_area(self, parent: ttk.Frame) -> Tuple[tk.Canvas, ttk.Frame]:
        canvas = tk.Canvas(parent, borderwidth=0, highlightthickness=0)
        scroll = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=canvas.yview)
        content = ttk.Frame(canvas)
        content.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=content, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self._enable_mousewheel_scroll(canvas, content)
        return canvas, content

    def _enable_mousewheel_scroll(self, canvas: tk.Canvas, content: ttk.Frame) -> None:
        def on_mousewheel(event: tk.Event) -> str:
            if getattr(event, "num", None) == 4:
                canvas.yview_scroll(-1, "units")
            elif getattr(event, "num", None) == 5:
                canvas.yview_scroll(1, "units")
            else:
                delta = int(-1 * (event.delta / 120))
                if delta == 0:
                    delta = -1 if event.delta > 0 else 1
                canvas.yview_scroll(delta, "units")
            return "break"

        def bind_mousewheel(_event: tk.Event) -> None:
            canvas.bind_all("<MouseWheel>", on_mousewheel)
            canvas.bind_all("<Button-4>", on_mousewheel)
            canvas.bind_all("<Button-5>", on_mousewheel)

        def unbind_mousewheel(_event: tk.Event) -> None:
            canvas.unbind_all("<MouseWheel>")
            canvas.unbind_all("<Button-4>")
            canvas.unbind_all("<Button-5>")

        for widget in (canvas, content):
            widget.bind("<Enter>", bind_mousewheel)
            widget.bind("<Leave>", unbind_mousewheel)

    # ------------------------------------------------------------------
    # Overview
    # ------------------------------------------------------------------
    def _build_overview_frame(self) -> ttk.Frame:
        frame = ttk.Frame(self.main)
        ttk.Label(frame, text="Step 0: 結果一覧", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="このセッションで取得したNASA-TLX結果を表示します．").pack(anchor=tk.W, pady=(8, 14))

        columns = ("proband", "task", "method", "score", "saved")
        self.overview_tree = ttk.Treeview(frame, columns=columns, show="headings", height=15)
        for column, label, width in [
            ("proband", "被験者名", 180),
            ("task", "条件", 150),
            ("method", "計算方法", 100),
            ("score", "総合スコア", 100),
            ("saved", "保存先", 320),
        ]:
            self.overview_tree.heading(column, text=label)
            self.overview_tree.column(column, width=width)
        self.overview_tree.column("score", anchor=tk.E)
        self.overview_tree.pack(fill=tk.BOTH, expand=True, pady=(0, 14))

        button_row = ttk.Frame(frame)
        button_row.pack(fill=tk.X)
        ttk.Button(button_row, text="Step 1へ進む", command=lambda: self.show_frame("step1")).pack(side=tk.LEFT)
        ttk.Button(button_row, text="信頼性アンケートへ進む", command=lambda: self.show_frame("trust")).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_row, text="終了", command=self.destroy).pack(side=tk.RIGHT)
        return frame

    def _refresh_overview(self) -> None:
        for item in self.overview_tree.get_children():
            self.overview_tree.delete(item)
        for result in self.state_data.all_results:
            self.overview_tree.insert(
                "",
                tk.END,
                values=(
                    result.proband_name,
                    result.task_name,
                    result.method,
                    f"{result.score:.2f}",
                    str(result.saved_path) if result.saved_path else "未保存",
                ),
            )

    # ------------------------------------------------------------------
    # Step 1
    # ------------------------------------------------------------------
    def _build_step1_frame(self) -> ttk.Frame:
        frame = ttk.Frame(self.main)
        ttk.Label(frame, text="Step 1: 被験者とタスクの選択", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)

        form = ttk.Frame(frame)
        form.pack(fill=tk.X, pady=(18, 14))
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text="被験者名").grid(row=0, column=0, sticky=tk.W, padx=(0, 12), pady=8)
        self.proband_var = tk.StringVar(value=self.state_data.proband_name)
        ttk.Entry(form, textvariable=self.proband_var).grid(row=0, column=1, sticky=tk.EW, pady=8)

        ttk.Label(form, text="タスク名").grid(row=1, column=0, sticky=tk.W, padx=(0, 12), pady=8)
        self.task_var = tk.StringVar(value=TASKS[0][1])
        self.task_combo = ttk.Combobox(
            form,
            textvariable=self.task_var,
            values=[label for _, label, _ in TASKS],
            state="readonly",
        )
        self.task_combo.grid(row=1, column=1, sticky=tk.EW, pady=8)

        self.previous_task_var = tk.StringVar(value="")
        ttk.Label(
            form,
            textvariable=self.previous_task_var,
            foreground="gray",
        ).grid(row=2, column=1, sticky=tk.W, pady=(0, 8))

        self.raw_tlx_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            frame,
            text="一対比較をスキップして単純平均（Raw-TLX）で計算する",
            variable=self.raw_tlx_var,
        ).pack(anchor=tk.W, pady=(4, 22))

        instruction_box = ttk.LabelFrame(frame, text="NASA-TLX回答前の教示", padding=12)
        instruction_box.pack(fill=tk.X, pady=(0, 22))
        ttk.Label(instruction_box, text=NASA_TLX_INSTRUCTION, wraplength=850, justify=tk.LEFT).pack(anchor=tk.W)

        button_row = ttk.Frame(frame)
        button_row.pack(fill=tk.X)
        ttk.Button(button_row, text="結果一覧に戻る", command=lambda: self.show_frame("overview")).pack(side=tk.LEFT)
        ttk.Button(button_row, text="Step 2へ進む", command=self._start_step2).pack(side=tk.RIGHT)
        return frame
    
    def _refresh_step1_status(self) -> None:
        if self.state_data.last_completed_task_name:
            self.previous_task_var.set(
                f"直前に実施した対象条件: {self.state_data.last_completed_task_name}"
            )
        else:
            self.previous_task_var.set("")

    def _start_step2(self) -> None:
        proband_name = self.proband_var.get().strip()
        if not proband_name:
            messagebox.showerror("入力エラー", "被験者名を入力してください．")
            return

        task_id, task_name, condition_dir = get_task_info(self.task_var.get())
        self.state_data.proband_name = proband_name
        self.state_data.task_id = task_id
        self.state_data.task_name = task_name
        self.state_data.condition_dir = condition_dir
        self.state_data.raw_tlx = bool(self.raw_tlx_var.get())
        self.state_data.ratings = [50] * len(DEMANDS)
        self.state_data.weights = [0] * len(DEMANDS)
        self.state_data.pairwise_pairs = []
        self.state_data.pairwise_index = 0
        self.state_data.current_result = None
        for var in self.slider_vars:
            var.set(50)
        self.show_frame("step2")

    # ------------------------------------------------------------------
    # Step 2
    # ------------------------------------------------------------------
    def _build_step2_frame(self) -> ttk.Frame:
        frame = ttk.Frame(self.main)
        ttk.Label(frame, text="Step 2: 評価尺度", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)

        self.step2_info_var = tk.StringVar(value="")
        ttk.Label(
            frame,
            textvariable=self.step2_info_var,
            font=("TkDefaultFont", 11)
        ).pack(anchor=tk.W, pady=(8, 0))

        scroll_container = ttk.Frame(frame)
        scroll_container.pack(fill=tk.BOTH, expand=True, pady=(14, 10))
        _, content = self._build_scroll_area(scroll_container)

        self.slider_vars: List[tk.IntVar] = []
        for demand_id, demand_label in DEMANDS:
            block = ttk.LabelFrame(content, text=demand_label, padding=12)
            block.pack(fill=tk.X, expand=True, padx=(0, 10), pady=(0, 12))
            ttk.Label(block, text=DESCRIPTIONS[demand_id], wraplength=800, justify=tk.LEFT).pack(anchor=tk.W, pady=(0, 8))

            scale_row = ttk.Frame(block)
            scale_row.pack(fill=tk.X)
            if demand_id == "performance":
                left_label, right_label = "良い（満足）", "悪い（不満）"
            elif demand_id == "effort":
                left_label, right_label = "少ない", "多い"
            else:
                left_label, right_label = "低い", "高い"

            ttk.Label(scale_row, text=left_label, width=12).pack(side=tk.LEFT)
            var = tk.IntVar(value=50)
            self.slider_vars.append(var)
            scale = tk.Scale(
                scale_row,
                from_=0,
                to=100,
                resolution=5,
                orient=tk.HORIZONTAL,
                variable=var,
                showvalue=False,
                highlightthickness=0,
            )
            scale.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
            ttk.Label(scale_row, textvariable=var, width=4, anchor=tk.E).pack(side=tk.LEFT, padx=(4, 8))
            ttk.Label(scale_row, text=right_label, width=12).pack(side=tk.LEFT)

        button_row = ttk.Frame(frame)
        button_row.pack(fill=tk.X)
        ttk.Button(button_row, text="Step 1に戻る", command=lambda: self.show_frame("step1")).pack(side=tk.LEFT)
        ttk.Button(button_row, text="次へ", command=self._finish_step2).pack(side=tk.RIGHT)
        return frame

    def _refresh_step2_header(self) -> None:
        self.step2_info_var.set(
            f"被験者名: {self.state_data.proband_name or '未入力'}    対象条件: {self.state_data.task_name}"
        )

    def _finish_step2(self) -> None:
        self.state_data.ratings = [int(round(var.get() / 5) * 5) for var in self.slider_vars]
        if self.state_data.raw_tlx:
            self.state_data.current_result = self._calculate_result(raw_tlx=True)
            self._save_current_result()
            self._auto_save_current_csv()
            self.show_frame("step4")
            return

        self.state_data.weights = [0] * len(DEMANDS)
        self.state_data.pairwise_pairs = build_pairwise_pairs()
        self.state_data.pairwise_index = 0
        self.show_frame("step3")

    # ------------------------------------------------------------------
    # Step 3
    # ------------------------------------------------------------------
    def _build_step3_frame(self) -> ttk.Frame:
        frame = ttk.Frame(self.main)
        ttk.Label(frame, text="Step 3: 一対比較", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)
        ttk.Label(frame, text="各組み合わせについて，作業負荷への影響がより大きかった尺度を選択してください．").pack(anchor=tk.W, pady=(8, 30))
        self.pair_progress_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.pair_progress_var, font=("TkDefaultFont", 12, "bold")).pack(pady=(0, 14))
        self.pair_question_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.pair_question_var, font=("TkDefaultFont", 14)).pack(pady=(0, 20))

        button_row = ttk.Frame(frame)
        button_row.pack(pady=20)
        self.pair_left_button = ttk.Button(button_row, text="", command=lambda: self._select_pairwise(0))
        self.pair_right_button = ttk.Button(button_row, text="", command=lambda: self._select_pairwise(1))
        self.pair_left_button.pack(side=tk.LEFT, padx=20, ipadx=22, ipady=12)
        ttk.Label(button_row, text="または").pack(side=tk.LEFT)
        self.pair_right_button.pack(side=tk.LEFT, padx=20, ipadx=22, ipady=12)
        ttk.Button(frame, text="Step 2に戻る", command=lambda: self.show_frame("step2")).pack(anchor=tk.W, side=tk.BOTTOM, pady=(20, 0))
        return frame

    def _refresh_pairwise(self) -> None:
        total = len(self.state_data.pairwise_pairs)
        index = self.state_data.pairwise_index
        if index >= total:
            self.state_data.current_result = self._calculate_result(raw_tlx=False)
            self._save_current_result()
            self._auto_save_current_csv()
            self.show_frame("step4")
            return

        left_index, right_index = self.state_data.pairwise_pairs[index]
        self.pair_progress_var.set(f"{index + 1} / {total} 組")
        self.pair_question_var.set("作業負荷への影響がより大きかった尺度はどちらですか？")
        self.pair_left_button.configure(text=DEMANDS[left_index][1])
        self.pair_right_button.configure(text=DEMANDS[right_index][1])

    def _select_pairwise(self, side: int) -> None:
        index = self.state_data.pairwise_index
        left_index, right_index = self.state_data.pairwise_pairs[index]
        selected_index = left_index if side == 0 else right_index
        self.state_data.weights[selected_index] += 1
        self.state_data.pairwise_index += 1
        if self.state_data.pairwise_index >= len(self.state_data.pairwise_pairs):
            self.state_data.current_result = self._calculate_result(raw_tlx=False)
            self._save_current_result()
            self._auto_save_current_csv()
            self.show_frame("step4")
        else:
            self._refresh_pairwise()

    # ------------------------------------------------------------------
    # Step 4
    # ------------------------------------------------------------------
    def _build_step4_frame(self) -> ttk.Frame:
        frame = ttk.Frame(self.main)
        ttk.Label(frame, text="Step 4: NASA-TLX結果", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)
        self.result_info_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.result_info_var, font=("TkDefaultFont", 11)).pack(anchor=tk.W, pady=(8, 12))

        columns = ("scale", "rating", "weight", "product")
        self.result_tree = ttk.Treeview(frame, columns=columns, show="headings", height=9)
        for column, label, width in [
            ("scale", "尺度", 220),
            ("rating", "スコア", 100),
            ("weight", "重み", 100),
            ("product", "積", 100),
        ]:
            self.result_tree.heading(column, text=label)
            self.result_tree.column(column, width=width)
        for column in ("rating", "weight", "product"):
            self.result_tree.column(column, anchor=tk.E)
        self.result_tree.pack(fill=tk.BOTH, expand=True, pady=(0, 12))

        self.result_score_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.result_score_var, font=("TkDefaultFont", 15, "bold")).pack(anchor=tk.E, pady=(0, 8))
        self.save_status_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.save_status_var).pack(anchor=tk.E, pady=(0, 20))

        next_box = ttk.LabelFrame(frame, text="次に進むアンケート", padding=12)
        next_box.pack(fill=tk.X, pady=(0, 14))
        ttk.Label(
            next_box,
            text="必要に応じて，信頼性アンケートに進んでください．実施しない場合は結果一覧に戻れます．",
            wraplength=850,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(0, 10))
        ttk.Button(next_box, text="2. 信頼性アンケートへ進む", command=lambda: self.show_frame("trust")).pack(side=tk.LEFT)
        ttk.Button(
            next_box,
            text="3. 事後ヒアリングへ進む",
            command=self._launch_interview_pyqt,
        ).pack(side=tk.LEFT, padx=(10, 0))

        button_row = ttk.Frame(frame)
        button_row.pack(fill=tk.X)
        ttk.Button(button_row, text="NASA-TLXをCSVで保存", command=self._manual_save_tlx_csv).pack(side=tk.LEFT)
        ttk.Button(button_row, text="同じ被験者で別タスクを実施", command=self._restart_same_proband).pack(side=tk.LEFT, padx=(10, 0))
        ttk.Button(button_row, text="結果一覧に戻る", command=lambda: self.show_frame("overview")).pack(side=tk.RIGHT)
        return frame

    def _launch_interview_pyqt(self) -> None:
        proband_name = self._get_current_proband_name()

        if not proband_name:
            messagebox.showerror("起動エラー", "被験者名が未入力です．")
            return

        script_path = Path(__file__).with_name("interview_pyqt6.py")

        if not script_path.exists():
            messagebox.showerror(
                "起動エラー",
                f"事後ヒアリング画面のファイルが見つかりません．\n{script_path}",
            )
            return

        cmd = [
            sys.executable,
            str(script_path),
            "--proband",
            proband_name,
        ]

        if self.output_dir is not None:
            cmd.extend(["--output-dir", str(self.output_dir)])

        completed = subprocess.run(
            cmd,
            text=True,
            capture_output=True,
            check=False,
        )

        if completed.returncode != 0:
            messagebox.showerror(
                "起動エラー",
                "事後ヒアリング画面でエラーが発生しました．\n"
                + completed.stderr,
            )
            return

        self.show_frame("overview")

    def _refresh_result_view(self) -> None:
        result = self.state_data.current_result
        if result is None:
            return
        self.result_info_var.set(f"被験者名: {result.proband_name}    条件: {result.task_name}    計算方法: {result.method}")
        for item in self.result_tree.get_children():
            self.result_tree.delete(item)
        for index, (_, demand_label) in enumerate(DEMANDS):
            self.result_tree.insert(
                "",
                tk.END,
                values=(demand_label, result.ratings[index], result.weights[index], result.products[index]),
            )
        self.result_score_var.set(f"{result.method}スコア: {result.score:.2f}")
        self.save_status_var.set(f"保存済み: {result.saved_path}" if result.saved_path else "未保存")

    def _calculate_result(self, raw_tlx: bool) -> Result:
        ratings = list(self.state_data.ratings)
        if raw_tlx:
            weights = [1] * len(DEMANDS)
            products = ratings[:]
            score_sum = sum(ratings)
            weight_sum = len(DEMANDS)
            score = round(score_sum / len(DEMANDS), 2)
            method = "Raw-TLX"
        else:
            weights = list(self.state_data.weights)
            products = [rating * weight for rating, weight in zip(ratings, weights)]
            score_sum = sum(products)
            weight_sum = sum(weights)
            if weight_sum == 0:
                raise RuntimeError("一対比較の重みが計算されていません．")
            score = round(score_sum / weight_sum, 2)
            method = "WWL"

        return Result(
            proband_name=self.state_data.proband_name,
            task_id=self.state_data.task_id,
            task_name=self.state_data.task_name,
            condition_dir=self.state_data.condition_dir,
            method=method,
            raw_tlx=raw_tlx,
            ratings=ratings,
            weights=weights,
            products=products,
            score_sum=score_sum,
            weight_sum=weight_sum,
            score=score,
        )

    def _save_current_result(self) -> None:
        result = self.state_data.current_result
        if result is None:
            return
        for index, existing in enumerate(self.state_data.all_results):
            same_key = existing.proband_name == result.proband_name and existing.task_id == result.task_id and existing.method == result.method
            if same_key:
                self.state_data.all_results[index] = result
                return
        self.state_data.all_results.append(result)

    # ------------------------------------------------------------------
    # Trust questionnaire
    # ------------------------------------------------------------------
    def _build_trust_frame(self) -> ttk.Frame:
        frame = ttk.Frame(self.main)
        ttk.Label(frame, text="2. 信頼性アンケート（システムへの依存度）", font=("TkDefaultFont", 18, "bold")).pack(anchor=tk.W)
        self.trust_header_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.trust_header_var).pack(anchor=tk.W, pady=(8, 8))
        ttk.Label(frame, text="5段階評価：1. 全くそう思わない ～ 5. 非常にそう思う", font=("TkDefaultFont", 11, "bold")).pack(anchor=tk.W, pady=(0, 12))

        scroll_container = ttk.Frame(frame)
        scroll_container.pack(fill=tk.BOTH, expand=True, pady=(0, 12))
        _, content = self._build_scroll_area(scroll_container)

        self.trust_vars: Dict[str, tk.IntVar] = {}
        for item_id, category, question in TRUST_ITEMS:
            item_frame = ttk.LabelFrame(content, text=category, padding=12)
            item_frame.pack(fill=tk.X, expand=True, padx=(0, 10), pady=(0, 12))
            ttk.Label(item_frame, text=question, wraplength=820, justify=tk.LEFT).pack(anchor=tk.W, pady=(0, 8))
            var = tk.IntVar(value=3)
            self.trust_vars[item_id] = var
            radio_row = ttk.Frame(item_frame)
            radio_row.pack(anchor=tk.W)
            for value in range(1, 6):
                ttk.Radiobutton(radio_row, text=LIKERT_LABELS[value], variable=var, value=value).pack(anchor=tk.W, pady=1)

        self.trust_save_status_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.trust_save_status_var).pack(anchor=tk.E, pady=(0, 10))
        button_row = ttk.Frame(frame)
        button_row.pack(fill=tk.X)
        ttk.Button(
            button_row,
            text="NASA-TLX結果に戻る",
            command=lambda: self.show_frame("step4"),
        ).pack(side=tk.LEFT)

        ttk.Button(
            button_row,
            text="保存して結果一覧へ",
            command=lambda: self._save_trust_survey(next_action="overview"),
        ).pack(side=tk.RIGHT)

        ttk.Button(
            button_row,
            text="保存して事後ヒアリングへ",
            command=lambda: self._save_trust_survey(next_action="interview"),
        ).pack(side=tk.RIGHT, padx=(0, 10))
        return frame

    def _refresh_trust_header(self) -> None:
        self.trust_header_var.set(f"被験者名: {self.state_data.proband_name or '未入力'}    対象条件: {self.state_data.task_name}")
        if self.state_data.task_id != "system_with":
            self.trust_save_status_var.set("注：このアンケートは通常『システムあり』セッション後に実施します．")
        else:
            self.trust_save_status_var.set("")

    def _save_trust_survey(self, next_action: str = "overview") -> None:
        proband_name = self._get_current_proband_name()
        if not proband_name:
            messagebox.showerror("保存エラー", "被験者名が未入力です．Step 1で被験者名を入力してください．")
            return

        result = TrustSurveyResult(
            proband_name=proband_name,
            task_id=self.state_data.task_id,
            task_name=self.state_data.task_name,
            condition_dir=self.state_data.condition_dir,
            answers={item_id: var.get() for item_id, var in self.trust_vars.items()},
        )
        try:
            path = self._save_survey_result(
                result_dir=self._condition_result_dir(result.proband_name, result.condition_dir),
                default_filename=self._trust_csv_filename(result),
                rows=self._build_trust_csv_rows(result),
                dialog_title="信頼性アンケートCSVを保存",
            )
        except OSError as error:
            messagebox.showerror("保存エラー", f"信頼性アンケートの保存に失敗しました．\n{error}")
            return
        if path is None:
            return

        result.saved_path = path
        self.state_data.trust_results.append(result)
        self.trust_save_status_var.set(f"保存済み: {path}")

        if next_action == "interview":
            self._launch_interview_pyqt()
        else:
            self.show_frame("overview")

    # ------------------------------------------------------------------
    # 3. Post-experiment interview
    # ------------------------------------------------------------------
    def _build_interview_frame(self) -> ttk.Frame:
        frame = ttk.Frame(self.main)

        ttk.Label(
            frame,
            text="3. 事後ヒアリング（見逃し理由の定性分析）",
            font=("TkDefaultFont", 18, "bold"),
        ).pack(anchor=tk.W)

        self.interview_header_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.interview_header_var).pack(anchor=tk.W, pady=(8, 8))

        ttk.Label(
            frame,
            text="対話形式で聞き取りながら，実験者がメモを入力してください．録音を併用する場合も，ここには要点を記録してください．",
            wraplength=850,
            justify=tk.LEFT,
        ).pack(anchor=tk.W, pady=(0, 12))

        scroll_container = ttk.Frame(frame)
        scroll_container.pack(fill=tk.BOTH, expand=True, pady=(0, 12))
        _, content = self._build_scroll_area(scroll_container)

        self.interview_texts: Dict[str, tk.Text] = {}

        for item_id, question in INTERVIEW_ITEMS:
            item_frame = ttk.LabelFrame(content, text=question, padding=10)
            item_frame.pack(fill=tk.X, expand=True, padx=(0, 10), pady=(0, 12))

            text = tk.Text(
                item_frame,
                height=4,
                wrap=tk.WORD,
                font=("Noto Sans CJK JP", 11),
                takefocus=True,
                insertwidth=2,
            )
            text.pack(fill=tk.X, expand=True)
            text.bind("<Button-1>", lambda event, widget=text: widget.focus_set(), add="+")
            self.interview_texts[item_id] = text

        self.interview_save_status_var = tk.StringVar(value="")
        ttk.Label(frame, textvariable=self.interview_save_status_var).pack(anchor=tk.E, pady=(0, 10))

        button_row = ttk.Frame(frame)
        button_row.pack(fill=tk.X)

        ttk.Button(
            button_row,
            text="NASA-TLX結果に戻る",
            command=lambda: self.show_frame("step4"),
        ).pack(side=tk.LEFT)

        ttk.Button(
            button_row,
            text="信頼性アンケートへ戻る",
            command=lambda: self.show_frame("trust"),
        ).pack(side=tk.LEFT, padx=(10, 0))

        ttk.Button(
            button_row,
            text="保存して結果一覧へ",
            command=self._save_interview,
        ).pack(side=tk.RIGHT)

        return frame


    def _refresh_interview_header(self) -> None:
        self.interview_header_var.set(
            f"被験者名: {self.state_data.proband_name or '未入力'}"
        )

    # ------------------------------------------------------------------
    # CSV helpers
    # ------------------------------------------------------------------
    def _get_current_proband_name(self) -> str:
        return self.state_data.proband_name or self.proband_var.get().strip()

    def _condition_result_dir(self, proband_name: str, condition_dir: str) -> Optional[Path]:
        if self.output_dir is None:
            return None
        return self.output_dir / sanitize_filename(proband_name) / condition_dir

    def _tlx_csv_filename(self, result: Result) -> str:
        return f"step01_nasa_tlx_{timestamp()}.csv"

    def _trust_csv_filename(self, result: TrustSurveyResult) -> str:
        return f"step02_trust_survey_{timestamp()}.csv"

    def _build_tlx_csv_rows(self, result: Result) -> List[List[object]]:
        rows: List[List[object]] = [
            ["アンケート種別", "NASA-TLX"],
            ["被験者名", result.proband_name],
            ["条件", result.task_name],
            ["条件ディレクトリ", result.condition_dir],
            ["計算方法", result.method],
            ["一対比較スキップ", "あり" if result.raw_tlx else "なし"],
            ["総合ワークロードスコア", f"{result.score:.2f}"],
            [],
            ["尺度", "スコア", "重み", "積"],
        ]
        for index, (_, demand_label) in enumerate(DEMANDS):
            rows.append([demand_label, result.ratings[index], result.weights[index], result.products[index]])
        return rows

    def _build_trust_csv_rows(self, result: TrustSurveyResult) -> List[List[object]]:
        rows: List[List[object]] = [
            ["アンケート種別", "信頼性アンケート"],
            ["被験者名", result.proband_name],
            ["対象条件", result.task_name],
            ["条件ディレクトリ", result.condition_dir],
            ["尺度", "質問文", "回答値", "回答ラベル"],
        ]
        for item_id, category, question in TRUST_ITEMS:
            value = result.answers[item_id]
            rows.append([category, question, value, LIKERT_LABELS[value]])
        return rows

    def _write_rows_to_csv(self, path: Path, rows: List[List[object]]) -> None:
        with path.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.writer(file)
            writer.writerows(rows)

    def _unique_csv_path(self, directory: Path, filename: str) -> Path:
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

    def _auto_save_current_csv(self) -> None:
        result = self.state_data.current_result
        if result is None:
            return
        directory = self._condition_result_dir(result.proband_name, result.condition_dir)
        if directory is None:
            return
        try:
            path = self._unique_csv_path(directory, self._tlx_csv_filename(result))
            self._write_rows_to_csv(path, self._build_tlx_csv_rows(result))
        except OSError as error:
            messagebox.showerror("自動保存エラー", f"CSVの自動保存に失敗しました．\n{error}")
            return
        result.saved_path = path

    def _save_survey_result(self, result_dir: Optional[Path], default_filename: str, rows: List[List[object]], dialog_title: str) -> Optional[Path]:
        if result_dir is not None:
            path = self._unique_csv_path(result_dir, default_filename)
            self._write_rows_to_csv(path, rows)
            return path

        path_str = filedialog.asksaveasfilename(
            title=dialog_title,
            defaultextension=".csv",
            initialfile=default_filename,
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not path_str:
            return None
        path = Path(path_str)
        self._write_rows_to_csv(path, rows)
        return path

    def _manual_save_tlx_csv(self) -> None:
        result = self.state_data.current_result
        if result is None:
            messagebox.showerror("保存エラー", "保存できる結果がありません．")
            return
        path = filedialog.asksaveasfilename(
            title="NASA-TLX CSVファイルを保存",
            defaultextension=".csv",
            initialfile=self._tlx_csv_filename(result),
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        )
        if not path:
            return
        try:
            self._write_rows_to_csv(Path(path), self._build_tlx_csv_rows(result))
        except OSError as error:
            messagebox.showerror("保存エラー", f"CSVの保存に失敗しました．\n{error}")
            return
        messagebox.showinfo("保存完了", f"CSVを保存しました．\n{path}")

    def _restart_same_proband(self) -> None:
        self.state_data.last_completed_task_name = self.state_data.task_name
        self.proband_var.set(self.state_data.proband_name)
        self.show_frame("step1")

    def _post_experiment_result_dir(self, proband_name: str) -> Optional[Path]:
        if self.output_dir is None:
            return None
        return self.output_dir / sanitize_filename(proband_name) / "post_experiment"


    def _interview_csv_filename(self, result: InterviewResult) -> str:
        return f"step03_interview_{timestamp()}.csv"


    def _build_interview_csv_rows(self, result: InterviewResult) -> List[List[object]]:
        rows: List[List[object]] = [
            ["アンケート種別", "事後ヒアリング"],
            ["被験者名", result.proband_name],
            ["質問項目", "回答・メモ"],
        ]

        for item_id, question in INTERVIEW_ITEMS:
            rows.append([question, result.answers.get(item_id, "")])

        return rows

    def _save_interview(self) -> None:
        proband_name = self._get_current_proband_name()

        if not proband_name:
            messagebox.showerror("保存エラー", "被験者名が未入力です．Step 1で被験者名を入力してください．")
            return

        result = InterviewResult(
            proband_name=proband_name,
            answers={
                item_id: text.get("1.0", tk.END).strip()
                for item_id, text in self.interview_texts.items()
            },
        )

        try:
            path = self._save_survey_result(
                result_dir=self._post_experiment_result_dir(result.proband_name),
                default_filename=self._interview_csv_filename(result),
                rows=self._build_interview_csv_rows(result),
                dialog_title="事後ヒアリングCSVを保存",
            )
        except OSError as error:
            messagebox.showerror("保存エラー", f"事後ヒアリングの保存に失敗しました．\n{error}")
            return

        if path is None:
            return

        result.saved_path = path
        self.state_data.interview_results.append(result)
        self.interview_save_status_var.set(f"保存済み: {path}")
        self.show_frame("overview")

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="NASA-TLX desktop application")
    parser.add_argument("--proband", default="", help="被験者名の初期値．例: --proband TaroYamada")
    parser.add_argument(
        "--output-dir",
        default="/app/results",
        help="結果CSVを保存するルートディレクトリ．Dockerでは通常 /app/results を指定します．",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    app = NasaTlxApp(initial_proband=args.proband, output_dir=args.output_dir)
    app.mainloop()


if __name__ == "__main__":
    main()

import copy
import json
import os
import random
import re
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk

# Configure modern theme and appearance
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

# Fallback 10-question bank if data.json is not found
DEFAULT_QUIZ_DATA = {
    "question": [
        "Which Python data type is immutable?",
        "Which Tkinter widget displays single-line text or images?",
        "What method starts the Tkinter event loop?",
        "Which module is used in Python to parse JSON files?",
        "What is the default return value of a Python function without a return statement?",
        "Which keyword is used to define a class in Python?",
        "What does the len() function return when passed a list of 5 items?",
        "Which operator is used for floor division in Python?",
        "How do you start a single-line comment in Python?",
        "Which method adds an item to the end of a Python list?"
    ],
    "answer": [2, 1, 3, 4, 2, 1, 3, 2, 4, 1],
    "options": [
        ["List", "Tuple", "Dictionary", "Set"],
        ["Label", "Entry", "Canvas", "Frame"],
        ["root.run()", "root.start()", "root.mainloop()", "root.execute()"],
        ["csv", "pickle", "os", "json"],
        ["0", "None", "False", "Empty String"],
        ["class", "def", "struct", "object"],
        ["4", "6", "5", "IndexError"],
        ["/", "//", "%", "**"],
        ["//", "/*", "<!--", "#"],
        ["append()", "insert()", "extend()", "add()"]
    ]
}


class ModernQuizApp:
    def __init__(self, root, data, json_path):
        self.root = root
        self.json_path = json_path
        self.root.title("Python Knowledge Quiz")
        self.root.geometry("940x610")
        self.root.resizable(False, False)

        # Keep clean copy of base quiz data for saving/reloading
        self.base_data = copy.deepcopy(data)
        self.questions = [self.clean_prefix(q)
                          for q in self.base_data["question"]]
        self.options = [list(opts) for opts in self.base_data["options"]]
        self.answers = list(self.base_data["answer"])

        self.data_size = len(self.questions)
        self.q_no = 0
        self.opt_selected = tk.IntVar(value=0)

        # Track per-question user responses: {question_index: selected_option_int}
        self.user_answers = {}
        self.nav_buttons = []

        # Randomize question sequence immediately on startup
        self.shuffle_questions()

        self.setup_header()
        self.setup_quiz_ui()
        self.load_question(0)

    @staticmethod
    def clean_prefix(text):
        """Remove any hardcoded 'Q1. ' style prefix so dynamic numbering stays accurate."""
        return re.sub(r"^[Qq]\d+[\.\:\)]\s*", "", text).strip()

    def shuffle_questions(self):
        """Randomize the order of questions while keeping options and answers aligned."""
        if self.data_size <= 1:
            return

        first_before = self.questions[0]
        combined = list(zip(self.questions, self.options, self.answers))
        random.shuffle(combined)

        # Ensure Q1 actually changes when more than 1 question exists
        if combined[0][0] == first_before:
            combined[0], combined[1] = combined[1], combined[0]

        q_tup, opt_tup, ans_tup = zip(*combined)
        self.questions = list(q_tup)
        self.options = [list(o) for o in opt_tup]
        self.answers = list(ans_tup)

    def shuffle_options(self):
        """Randomize option order for every question while keeping the right answer tracked."""
        for i in range(self.data_size):
            old_correct_idx = self.answers[i] - 1
            correct_text = self.options[i][old_correct_idx]

            shuffled = list(self.options[i])
            random.shuffle(shuffled)

            # Ensure the correct answer shifts position when possible
            if len(shuffled) > 1 and shuffled.index(correct_text) == old_correct_idx:
                swap_idx = (old_correct_idx + 1) % len(shuffled)
                shuffled[old_correct_idx], shuffled[swap_idx] = (
                    shuffled[swap_idx],
                    shuffled[old_correct_idx],
                )

            self.options[i] = shuffled
            self.answers[i] = shuffled.index(correct_text) + 1

    def setup_header(self):
        self.header_frame = ctk.CTkFrame(self.root, corner_radius=0, height=62)
        self.header_frame.pack(fill="x")

        self.title_label = ctk.CTkLabel(
            self.header_frame,
            text="PYTHON KNOWLEDGE QUIZ",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        self.title_label.pack(side="left", padx=25, pady=15)

        self.theme_switch = ctk.CTkSwitch(
            self.header_frame,
            text="Dark Mode",
            command=self.toggle_theme,
            font=ctk.CTkFont(size=12),
        )
        self.theme_switch.pack(side="right", padx=25)
        if ctk.get_appearance_mode() == "Dark":
            self.theme_switch.select()

        # Teacher button to add new questions
        self.add_q_btn = ctk.CTkButton(
            self.header_frame,
            text="+ Add Question",
            command=self.open_teacher_modal,
            width=135,
            height=34,
            fg_color="#0284C7",
            hover_color="#0369A1",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.add_q_btn.pack(side="right", padx=(0, 15))

    def setup_quiz_ui(self):
        # Main workspace container (Left = Question Card, Right = Number Box Grid)
        self.workspace = ctk.CTkFrame(self.root, fg_color="transparent")
        self.workspace.pack(fill="both", expand=True, padx=22, pady=18)

        # --- LEFT PANEL: Question & Immediate Feedback ---
        self.left_panel = ctk.CTkFrame(self.workspace, fg_color="transparent")
        self.left_panel.pack(side="left", fill="both",
                             expand=True, padx=(0, 15))

        # Top Progress Bar
        self.progress_label = ctk.CTkLabel(
            self.left_panel,
            text=f"Question 1 of {self.data_size}",
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.progress_label.pack(anchor="w")

        self.progress_bar = ctk.CTkProgressBar(self.left_panel, height=8)
        self.progress_bar.pack(fill="x", pady=(6, 12))
        self.progress_bar.set(0)

        # Question Card
        self.card_frame = ctk.CTkFrame(self.left_panel, corner_radius=15)
        self.card_frame.pack(fill="both", expand=True)

        self.question_label = ctk.CTkLabel(
            self.card_frame,
            text="",
            font=ctk.CTkFont(size=17, weight="bold"),
            wraplength=560,
            justify="left",
        )
        self.question_label.pack(anchor="w", padx=25, pady=(22, 12))

        self.radio_buttons = []
        for i in range(4):
            rb = ctk.CTkRadioButton(
                self.card_frame,
                text="",
                variable=self.opt_selected,
                value=i + 1,
                font=ctk.CTkFont(size=15),
                radiobutton_width=22,
                radiobutton_height=22,
            )
            rb.pack(anchor="w", padx=35, pady=8)
            self.radio_buttons.append(rb)

        # Immediate Right/Wrong Feedback Banner
        self.feedback_banner = ctk.CTkLabel(
            self.card_frame,
            text="",
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=8,
            height=42,
            wraplength=540,
        )
        self.feedback_banner.pack(fill="x", padx=25, pady=(14, 15))
        self.feedback_banner.pack_forget()

        # Bottom Action Buttons
        self.nav_frame = ctk.CTkFrame(self.left_panel, fg_color="transparent")
        self.nav_frame.pack(fill="x", pady=(14, 0))

        self.quit_btn = ctk.CTkButton(
            self.nav_frame,
            text="Quit",
            command=self.cleanup_and_exit,
            width=90,
            height=38,
            fg_color="#DC2626",
            hover_color="#B91C1C",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.quit_btn.pack(side="left")

        self.submit_btn = ctk.CTkButton(
            self.nav_frame,
            text="Check Answer",
            command=self.check_current_answer,
            width=145,
            height=38,
            fg_color="#16A34A",
            hover_color="#15803D",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.submit_btn.pack(side="right", padx=(10, 0))

        self.next_btn = ctk.CTkButton(
            self.nav_frame,
            text="Next →",
            command=self.next_question,
            width=120,
            height=38,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.next_btn.pack(side="right")

        # --- RIGHT PANEL: Box-Ticking Question Navigator (1 - N) ---
        self.right_panel = ctk.CTkFrame(
            self.workspace, width=245, corner_radius=15)
        self.right_panel.pack(side="right", fill="y")
        self.right_panel.pack_propagate(False)

        ctk.CTkLabel(
            self.right_panel,
            text="Question Navigator",
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(pady=(18, 8))

        # Done vs Remaining Summary Box
        self.stats_box = ctk.CTkFrame(
            self.right_panel,
            corner_radius=10,
            fg_color=("#E5E7EB", "#1F2937"),
        )
        self.stats_box.pack(fill="x", padx=15, pady=(0, 10))

        self.done_label = ctk.CTkLabel(
            self.stats_box,
            text="☑ Done: 0",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=("#15803D", "#4ADE80"),
        )
        self.done_label.pack(anchor="w", padx=12, pady=(8, 2))

        self.remain_label = ctk.CTkLabel(
            self.stats_box,
            text=f"☐ Remaining: {self.data_size}",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=("#374151", "#D1D5DB"),
        )
        self.remain_label.pack(anchor="w", padx=12, pady=(2, 8))

        # Scrollable Clickable Numbered Grid
        self.grid_frame = ctk.CTkScrollableFrame(
            self.right_panel, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True, padx=10, pady=4)

        self.rebuild_nav_grid()

        # Finish Quiz Button at Bottom of Sidebar
        self.finish_btn = ctk.CTkButton(
            self.right_panel,
            text="Finish & Review",
            command=self.finish_quiz,
            height=38,
            fg_color="#7C3AED",
            hover_color="#6D28D9",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.finish_btn.pack(fill="x", padx=15, pady=15)

    def rebuild_nav_grid(self):
        for widget in self.grid_frame.winfo_children():
            widget.destroy()

        self.nav_buttons = []
        for i in range(self.data_size):
            row = i // 2
            col = i % 2
            btn = ctk.CTkButton(
                self.grid_frame,
                text=f"☐ {i + 1}",
                width=86,
                height=36,
                corner_radius=8,
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda idx=i: self.jump_to_question(idx),
            )
            btn.grid(row=row, column=col, padx=5, pady=5)
            self.nav_buttons.append(btn)

    def open_teacher_modal(self):
        modal = ctk.CTkToplevel(self.root)
        modal.title("Teacher Panel — Add & Manage Questions")
        modal.geometry("560x680")
        modal.resizable(False, False)
        modal.transient(self.root)
        modal.grab_set()

        ctk.CTkLabel(
            modal,
            text="Add a New Quiz Question",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(pady=(16, 10))

        form_frame = ctk.CTkFrame(modal, corner_radius=12)
        form_frame.pack(fill="x", padx=22, pady=(0, 12))

        ctk.CTkLabel(
            form_frame,
            text="Question Text:",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", padx=18, pady=(12, 4))

        q_entry = ctk.CTkEntry(
            form_frame,
            placeholder_text="e.g., What does len() do in Python?",
            height=34,
        )
        q_entry.pack(fill="x", padx=18, pady=(0, 8))

        option_entries = []
        for idx in range(4):
            ctk.CTkLabel(
                form_frame,
                text=f"Option {idx + 1}:",
                font=ctk.CTkFont(size=12, weight="bold"),
            ).pack(anchor="w", padx=18, pady=(2, 1))

            opt_entry = ctk.CTkEntry(
                form_frame,
                placeholder_text=f"Enter choice {idx + 1}",
                height=30,
            )
            opt_entry.pack(fill="x", padx=18)
            option_entries.append(opt_entry)

        correct_row = ctk.CTkFrame(form_frame, fg_color="transparent")
        correct_row.pack(fill="x", padx=18, pady=(10, 12))

        ctk.CTkLabel(
            correct_row,
            text="Correct Answer Option:",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left")

        correct_var = ctk.StringVar(value="Option 1")
        correct_menu = ctk.CTkOptionMenu(
            correct_row,
            values=["Option 1", "Option 2", "Option 3", "Option 4"],
            variable=correct_var,
            width=140,
        )
        correct_menu.pack(side="right")

        def refresh_teacher_list():
            for widget in custom_scroll.winfo_children():
                widget.destroy()

            default_set = {self.clean_prefix(q)
                           for q in DEFAULT_QUIZ_DATA["question"]}
            custom_items = [
                (i, q) for i, q in enumerate(self.questions)
                if self.clean_prefix(q) not in default_set
            ]

            if not custom_items:
                ctk.CTkLabel(
                    custom_scroll,
                    text="No teacher-added questions yet. Default questions are protected.",
                    font=ctk.CTkFont(size=12),
                    text_color=("#6B7280", "#9CA3AF"),
                ).pack(pady=14)
                return

            for q_idx, q_text in custom_items:
                row = ctk.CTkFrame(custom_scroll, fg_color=(
                    "#E5E7EB", "#1F2937"), corner_radius=8)
                row.pack(fill="x", padx=4, pady=4)

                ctk.CTkLabel(
                    row,
                    text=q_text,
                    font=ctk.CTkFont(size=12),
                    wraplength=360,
                    justify="left",
                ).pack(side="left", padx=10, pady=8)

                ctk.CTkButton(
                    row,
                    text="Delete",
                    width=70,
                    height=28,
                    fg_color="#DC2626",
                    hover_color="#B91C1C",
                    font=ctk.CTkFont(size=12, weight="bold"),
                    command=lambda text=q_text: delete_teacher_question(text),
                ).pack(side="right", padx=8, pady=6)

        def delete_teacher_question(target_text):
            confirm = messagebox.askyesno(
                "Delete Question",
                f"Delete this teacher-added question?\n\n\"{target_text}\"",
                parent=modal,
            )
            if not confirm:
                return

            # Remove from active session
            if target_text in self.questions:
                del_idx = self.questions.index(target_text)
                self.questions.pop(del_idx)
                self.options.pop(del_idx)
                self.answers.pop(del_idx)
                self.data_size = len(self.questions)

                # Shift saved user answers so indexes stay aligned
                new_user_answers = {}
                for idx, ans in self.user_answers.items():
                    if idx < del_idx:
                        new_user_answers[idx] = ans
                    elif idx > del_idx:
                        new_user_answers[idx - 1] = ans
                self.user_answers = new_user_answers

                if self.q_no >= self.data_size:
                    self.q_no = max(0, self.data_size - 1)

            # Remove from base_data and persist to data.json
            cleaned_base = [self.clean_prefix(q)
                            for q in self.base_data["question"]]
            if target_text in cleaned_base:
                b_idx = cleaned_base.index(target_text)
                self.base_data["question"].pop(b_idx)
                self.base_data["options"].pop(b_idx)
                self.base_data["answer"].pop(b_idx)

                try:
                    with open(self.json_path, "w", encoding="utf-8") as f:
                        json.dump(self.base_data, f, indent=2)
                except OSError as err:
                    messagebox.showerror(
                        "Save Error", f"Could not update data.json:\n{err}", parent=modal)
                    return

            if hasattr(self, "workspace") and self.workspace.winfo_exists():
                self.rebuild_nav_grid()
                self.load_question(self.q_no)

            refresh_teacher_list()
            messagebox.showinfo(
                "Deleted", "Teacher question removed from data.json.", parent=modal)

        def save_new_question():
            q_text = self.clean_prefix(q_entry.get())
            opts = [e.get().strip() for e in option_entries]

            if not q_text or any(not o for o in opts):
                messagebox.showwarning(
                    "Incomplete Fields",
                    "Please fill in the question and all 4 options.",
                    parent=modal,
                )
                return

            correct_num = int(correct_var.get().split()[-1])

            # Save clean question text to data.json
            self.base_data["question"].append(q_text)
            self.base_data["options"].append(opts)
            self.base_data["answer"].append(correct_num)

            try:
                with open(self.json_path, "w", encoding="utf-8") as f:
                    json.dump(self.base_data, f, indent=2)
            except OSError as err:
                messagebox.showerror(
                    "Save Error", f"Could not write to data.json:\n{err}", parent=modal)
                return

            # Update active quiz session immediately
            self.questions.append(q_text)
            self.options.append(list(opts))
            self.answers.append(correct_num)
            self.data_size = len(self.questions)

            if hasattr(self, "workspace") and self.workspace.winfo_exists():
                self.rebuild_nav_grid()
                self.load_question(self.data_size - 1)

            # Clear inputs and refresh the custom questions list
            q_entry.delete(0, "end")
            for e in option_entries:
                e.delete(0, "end")
            refresh_teacher_list()
            messagebox.showinfo(
                "Saved", "Question added and saved to data.json!", parent=modal)

        btn_bar = ctk.CTkFrame(modal, fg_color="transparent")
        btn_bar.pack(pady=(0, 10))

        ctk.CTkButton(
            btn_bar,
            text="Cancel",
            command=modal.destroy,
            width=130,
            height=38,
            fg_color="#6B7280",
            hover_color="#4B5563",
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_bar,
            text="Save Question",
            command=save_new_question,
            width=155,
            height=38,
            fg_color="#16A34A",
            hover_color="#15803D",
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(side="left", padx=8)

        # Scrollable list of ONLY teacher-added questions
        custom_scroll = ctk.CTkScrollableFrame(
            modal,
            label_text="Teacher-Added Questions (Default questions cannot be deleted)",
            label_font=ctk.CTkFont(size=12, weight="bold"),
            height=135,
            corner_radius=10,
        )
        custom_scroll.pack(fill="x", padx=22, pady=(4, 14))

        refresh_teacher_list()

    def toggle_theme(self):
        if self.theme_switch.get() == 1:
            ctk.set_appearance_mode("Dark")
        else:
            ctk.set_appearance_mode("Light")

    def save_current_selection(self):
        """Save the selected option even if the user skipped 'Check Answer'."""
        selected = self.opt_selected.get()
        if selected != 0:
            self.user_answers[self.q_no] = selected

    def jump_to_question(self, index):
        self.save_current_selection()
        self.load_question(index)

    def update_navigator(self):
        done_count = len(self.user_answers)
        remain_count = self.data_size - done_count

        self.done_label.configure(text=f"☑ Done: {done_count}")
        self.remain_label.configure(text=f"☐ Remaining: {remain_count}")
        self.progress_bar.set(done_count / self.data_size)

        for i, btn in enumerate(self.nav_buttons):
            is_current = (i == self.q_no)
            border_w = 2 if is_current else 0
            border_c = ("#111827", "#FFFFFF") if is_current else (
                "#9CA3AF", "#374151")

            if i in self.user_answers:
                is_correct = (self.user_answers[i] == self.answers[i])
                if is_correct:
                    btn.configure(
                        text=f"✓ {i + 1}",
                        fg_color="#16A34A",
                        hover_color="#15803D",
                        text_color="white",
                        border_width=border_w,
                        border_color=border_c,
                    )
                else:
                    btn.configure(
                        text=f"✕ {i + 1}",
                        fg_color="#DC2626",
                        hover_color="#B91C1C",
                        text_color="white",
                        border_width=border_w,
                        border_color=border_c,
                    )
            else:
                btn.configure(
                    text=f"☐ {i + 1}",
                    fg_color=("#2563EB" if is_current else "#9CA3AF",
                              "#2563EB" if is_current else "#374151"),
                    hover_color="#1D4ED8",
                    text_color="white",
                    border_width=border_w,
                    border_color=border_c,
                )

    def load_question(self, index):
        self.q_no = index
        # Dynamically number Q1, Q2, ... based on the randomized sequence
        self.question_label.configure(
            text=f"Q{self.q_no + 1}. {self.questions[self.q_no]}")
        self.progress_label.configure(
            text=f"Question {self.q_no + 1} of {self.data_size}")

        for idx, option_text in enumerate(self.options[self.q_no]):
            self.radio_buttons[idx].configure(text=option_text)

        if self.q_no in self.user_answers:
            chosen = self.user_answers[self.q_no]
            self.opt_selected.set(chosen)
            for rb in self.radio_buttons:
                rb.configure(state="disabled")
            self.submit_btn.configure(state="disabled")
            self.show_immediate_feedback(chosen)
        else:
            self.opt_selected.set(0)
            for rb in self.radio_buttons:
                rb.configure(state="normal")
            self.submit_btn.configure(state="normal")
            self.feedback_banner.pack_forget()

        if self.q_no == self.data_size - 1:
            self.next_btn.configure(text="Finish →")
        else:
            self.next_btn.configure(text="Next →")

        self.update_navigator()

    def check_current_answer(self):
        chosen = self.opt_selected.get()
        if chosen == 0:
            messagebox.showwarning(
                "Selection Required", "Please select an option before checking your answer.")
            return

        self.user_answers[self.q_no] = chosen

        for rb in self.radio_buttons:
            rb.configure(state="disabled")
        self.submit_btn.configure(state="disabled")

        self.show_immediate_feedback(chosen)
        self.update_navigator()

    def show_immediate_feedback(self, chosen):
        correct_idx = self.answers[self.q_no]
        correct_text = self.options[self.q_no][correct_idx - 1]

        if chosen == correct_idx:
            self.feedback_banner.configure(
                text="✓ Correct! Well done.",
                fg_color=("#DCFCE7", "#14532D"),
                text_color=("#166534", "#86EFAC"),
            )
        else:
            self.feedback_banner.configure(
                text=f"✕ Wrong! The correct answer is: {correct_text}",
                fg_color=("#FEE2E2", "#7F1D1D"),
                text_color=("#991B1B", "#FCA5A5"),
            )
        self.feedback_banner.pack(fill="x", padx=25, pady=(14, 15))

    def next_question(self):
        self.save_current_selection()
        if self.q_no < self.data_size - 1:
            self.load_question(self.q_no + 1)
        else:
            self.finish_quiz()

    def finish_quiz(self):
        self.save_current_selection()
        self.update_navigator()
        unanswered = self.data_size - len(self.user_answers)
        if unanswered > 0:
            proceed = messagebox.askyesno(
                "Unanswered Questions",
                f"You still have {unanswered} unanswered question(s).\nDo you want to submit anyway?",
            )
            if not proceed:
                return

        self.show_results()

    def show_results(self):
        self.workspace.destroy()

        correct_count = sum(
            1 for idx, ans in self.user_answers.items() if ans == self.answers[idx]
        )
        wrong_count = self.data_size - correct_count
        score_percent = int((correct_count / self.data_size) * 100)

        self.result_container = ctk.CTkFrame(self.root, corner_radius=15)
        self.result_container.pack(fill="both", expand=True, padx=25, pady=20)

        ctk.CTkLabel(
            self.result_container,
            text=f"Quiz Completed!   Score: {score_percent}%",
            font=ctk.CTkFont(size=24, weight="bold"),
        ).pack(pady=(18, 4))

        ctk.CTkLabel(
            self.result_container,
            text=f"✓ Correct: {correct_count}   |   ✕ Wrong / Unanswered: {wrong_count}   |   Total: {self.data_size}",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=("#2563EB", "#60A5FA"),
        ).pack(pady=(0, 12))

        review_scroll = ctk.CTkScrollableFrame(
            self.result_container,
            label_text="Review of Incorrect / Unanswered Questions",
            label_font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=10,
        )
        review_scroll.pack(fill="both", expand=True, padx=20, pady=5)

        wrong_items = [
            i for i in range(self.data_size)
            if self.user_answers.get(i) != self.answers[i]
        ]

        if not wrong_items:
            ctk.CTkLabel(
                review_scroll,
                text="🎉 Perfect score! You answered every question correctly.",
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#16A34A",
            ).pack(pady=30)
        else:
            for idx in wrong_items:
                item_card = ctk.CTkFrame(
                    review_scroll,
                    corner_radius=8,
                    fg_color=("#F3F4F6", "#1F2937"),
                )
                item_card.pack(fill="x", padx=8, pady=6)

                ctk.CTkLabel(
                    item_card,
                    text=f"Q{idx + 1}. {self.questions[idx]}",
                    font=ctk.CTkFont(size=13, weight="bold"),
                    wraplength=760,
                    justify="left",
                ).pack(anchor="w", padx=12, pady=(8, 2))

                chosen_num = self.user_answers.get(idx)
                your_ans_text = (
                    self.options[idx][chosen_num -
                                      1] if chosen_num else "Not Answered"
                )
                correct_ans_text = self.options[idx][self.answers[idx] - 1]

                ctk.CTkLabel(
                    item_card,
                    text=f"✕ Your Answer: {your_ans_text}",
                    font=ctk.CTkFont(size=12),
                    text_color=("#DC2626", "#F87171"),
                ).pack(anchor="w", padx=12)

                ctk.CTkLabel(
                    item_card,
                    text=f"✓ Correct Answer: {correct_ans_text}",
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color=("#16A34A", "#4ADE80"),
                ).pack(anchor="w", padx=12, pady=(0, 8))

        btn_row = ctk.CTkFrame(self.result_container, fg_color="transparent")
        btn_row.pack(pady=14)

        ctk.CTkButton(
            btn_row,
            text="Retake Quiz (Shuffled)",
            command=self.restart_quiz,
            width=185,
            height=38,
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="left", padx=10)

        ctk.CTkButton(
            btn_row,
            text="Close App",
            command=self.cleanup_and_exit,
            width=150,
            height=38,
            fg_color="#DC2626",
            hover_color="#B91C1C",
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="left", padx=10)

    def restart_quiz(self):
        self.result_container.destroy()
        self.q_no = 0
        self.user_answers = {}
        self.shuffle_questions()
        self.shuffle_options()
        self.setup_quiz_ui()
        self.load_question(0)

    def cleanup_and_exit(self):
        """Phase 3: Handle cleanup tasks before closing the application."""
        self.user_answers.clear()
        self.root.destroy()


def main():
    """Phase 3: Instantiate the Quiz class and run the GUI loop."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    json_path = os.path.join(base_dir, "data.json")

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            quiz_data = json.load(f)
    except FileNotFoundError:
        quiz_data = copy.deepcopy(DEFAULT_QUIZ_DATA)

    app = ctk.CTk()
    quiz = ModernQuizApp(app, quiz_data, json_path)
    app.protocol("WM_DELETE_WINDOW", quiz.cleanup_and_exit)
    app.mainloop()


if __name__ == "__main__":
    main()

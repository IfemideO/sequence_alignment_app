# gui.py
# Tkinter GUI for the Sequence Alignment App

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading

from alignment import clean_sequence, validate_sequence, needleman_wunsch, smith_waterman
from database import init_database, save_alignment, get_all_records, delete_record


class AlignmentGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("🧬 Sequence Alignment App — CSC 442")
        self.root.geometry("1200x780")
        self.root.configure(bg='#0d1117')

        init_database()

        self.username_var  = tk.StringVar()
        self.algorithm_var = tk.StringVar(value='global')
        self.match_var     = tk.StringVar(value='1')
        self.mismatch_var  = tk.StringVar(value='-1')
        self.gap_var       = tk.StringVar(value='-2')

        self._build_ui()

    # ──────────────────────────────────────────────────────
    # UI CONSTRUCTION
    # ──────────────────────────────────────────────────────
    def _build_ui(self):
        # Header
        header = tk.Frame(self.root, bg='#161b22', height=55)
        header.pack(fill='x')
        header.pack_propagate(False)
        tk.Label(header, text="🧬  Sequence Alignment App — Needleman-Wunsch & Smith-Waterman",
                 font=('Courier', 15, 'bold'), bg='#161b22', fg='#58a6ff').pack(pady=14)

        # Main layout
        main = tk.Frame(self.root, bg='#0d1117')
        main.pack(fill='both', expand=True, padx=14, pady=10)

        left  = tk.Frame(main, bg='#161b22', width=380)
        right = tk.Frame(main, bg='#0d1117')
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 10))
        right.grid(row=0, column=1, sticky='nsew')
        main.grid_columnconfigure(0, weight=2)
        main.grid_columnconfigure(1, weight=3)
        main.grid_rowconfigure(0, weight=1)
        left.grid_propagate(False)

        self._build_left(left)
        self._build_right(right)

    def _build_left(self, parent):
        pad = {'padx': 12, 'pady': 4}

        # Username
        self._label(parent, "USERNAME").pack(anchor='w', **pad)
        tk.Entry(parent, textvariable=self.username_var,
                 font=('Courier', 11), bg='#0d1117', fg='#c9d1d9',
                 insertbackground='white', relief='flat',
                 highlightbackground='#30363d', highlightthickness=1
                 ).pack(fill='x', **pad)

        self._divider(parent)

        # Sequence 1
        self._label(parent, "SEQUENCE 1").pack(anchor='w', **pad)
        btn1 = tk.Frame(parent, bg='#161b22')
        btn1.pack(fill='x', **pad)
        self._btn(btn1, "📁 Upload", lambda: self._upload(self.seq1_text), '#1f6feb').pack(side='left')

        self.seq1_text = scrolledtext.ScrolledText(
            parent, height=5, font=('Courier', 11),
            bg='#0d1117', fg='#7ee787', insertbackground='white',
            relief='flat', highlightbackground='#30363d', highlightthickness=1
        )
        self.seq1_text.pack(fill='x', **pad)

        self._divider(parent)

        # Sequence 2
        self._label(parent, "SEQUENCE 2").pack(anchor='w', **pad)
        btn2 = tk.Frame(parent, bg='#161b22')
        btn2.pack(fill='x', **pad)
        self._btn(btn2, "📁 Upload", lambda: self._upload(self.seq2_text), '#1f6feb').pack(side='left')

        self.seq2_text = scrolledtext.ScrolledText(
            parent, height=5, font=('Courier', 11),
            bg='#0d1117', fg='#388bfd', insertbackground='white',
            relief='flat', highlightbackground='#30363d', highlightthickness=1
        )
        self.seq2_text.pack(fill='x', **pad)

        self._divider(parent)

        # Algorithm selection
        self._label(parent, "ALIGNMENT TYPE").pack(anchor='w', **pad)
        algo_frame = tk.Frame(parent, bg='#161b22')
        algo_frame.pack(fill='x', **pad)
        tk.Radiobutton(algo_frame, text='Global (Needleman-Wunsch)',
                       variable=self.algorithm_var, value='global',
                       bg='#161b22', fg='#c9d1d9', selectcolor='#0d1117',
                       font=('Courier', 10), activebackground='#161b22'
                       ).pack(anchor='w')
        tk.Radiobutton(algo_frame, text='Local (Smith-Waterman)',
                       variable=self.algorithm_var, value='local',
                       bg='#161b22', fg='#c9d1d9', selectcolor='#0d1117',
                       font=('Courier', 10), activebackground='#161b22'
                       ).pack(anchor='w')

        self._divider(parent)

        # Scoring parameters
        self._label(parent, "SCORING PARAMETERS").pack(anchor='w', **pad)
        scores_frame = tk.Frame(parent, bg='#161b22')
        scores_frame.pack(fill='x', **pad)

        for label, var, col in [
            ("Match",     self.match_var,    0),
            ("Mismatch",  self.mismatch_var, 1),
            ("Gap",       self.gap_var,      2),
        ]:
            box = tk.Frame(scores_frame, bg='#161b22')
            box.grid(row=0, column=col, padx=4, sticky='ew')
            tk.Label(box, text=label, font=('Courier', 9),
                     bg='#161b22', fg='#8b949e').pack()
            tk.Entry(box, textvariable=var, width=6,
                     font=('Courier', 11), bg='#0d1117', fg='#c9d1d9',
                     relief='flat', highlightbackground='#30363d',
                     highlightthickness=1, justify='center').pack()
        scores_frame.grid_columnconfigure(0, weight=1)
        scores_frame.grid_columnconfigure(1, weight=1)
        scores_frame.grid_columnconfigure(2, weight=1)

        self._divider(parent)

        # Buttons
        self._btn(parent, "⚡  RUN ALIGNMENT", self._run_alignment,
                  '#238636', font=('Courier', 13, 'bold'), height=2
                  ).pack(fill='x', **pad)
        self._btn(parent, "📚 View History", self._open_history,
                  '#30363d').pack(fill='x', **pad)

    def _build_right(self, parent):
        canvas = tk.Canvas(parent, bg='#0d1117', highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient='vertical', command=canvas.yview)
        self.results_frame = tk.Frame(canvas, bg='#0d1117')

        self.results_frame.bind('<Configure>',
            lambda e: canvas.configure(scrollregion=canvas.bbox('all')))

        canvas.create_window((0, 0), window=self.results_frame, anchor='nw')
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side='left', fill='both', expand=True)
        scrollbar.pack(side='right', fill='y')
        canvas.bind_all('<MouseWheel>',
            lambda e: canvas.yview_scroll(-1 * (e.delta // 120), 'units'))

        tk.Label(self.results_frame, text="Results will appear here after alignment.",
                 font=('Courier', 11), bg='#0d1117', fg='#6e7681').pack(pady=40)

    # ──────────────────────────────────────────────────────
    # WIDGET HELPERS
    # ──────────────────────────────────────────────────────
    def _label(self, parent, text):
        return tk.Label(parent, text=text, font=('Courier', 9, 'bold'),
                        bg=parent['bg'], fg='#8b949e')

    def _btn(self, parent, text, command, color, font=('Courier', 10), height=1):
        return tk.Button(parent, text=text, command=command,
                         bg=color, fg='white', font=font,
                         relief='flat', cursor='hand2',
                         activebackground=color, height=height, padx=10)

    def _divider(self, parent):
        tk.Frame(parent, bg='#30363d', height=1).pack(fill='x', padx=12, pady=8)

    def _result_card(self, title, icon=''):
        card = tk.Frame(self.results_frame, bg='#161b22',
                        highlightbackground='#30363d', highlightthickness=1)
        card.pack(fill='x', padx=8, pady=6)
        header = tk.Frame(card, bg='#21262d')
        header.pack(fill='x')
        tk.Label(header, text=f"{icon}  {title}",
                 font=('Courier', 11, 'bold'), bg='#21262d',
                 fg='#58a6ff', padx=12, pady=8).pack(anchor='w')
        body = tk.Frame(card, bg='#161b22')
        body.pack(fill='x', padx=12, pady=10)
        return body

    def _explanation_box(self, parent, text):
        tk.Label(parent, text="💬 Explanation", font=('Courier', 9, 'bold'),
                 bg='#161b22', fg='#8b949e').pack(anchor='w', pady=(8, 2))
        box = tk.Text(parent, font=('Courier', 9), bg='#0d1117', fg='#8b949e',
                      height=5, relief='flat', wrap='word',
                      highlightbackground='#21262d', highlightthickness=1)
        box.insert('1.0', text)
        box.config(state='disabled')
        box.pack(fill='x')

    # ──────────────────────────────────────────────────────
    # FILE UPLOAD
    # ──────────────────────────────────────────────────────
    def _upload(self, text_widget):
        filepath = filedialog.askopenfilename(
            filetypes=[("Text/FASTA", "*.txt *.fasta *.fa"), ("All", "*.*")]
        )
        if filepath:
            with open(filepath, 'r') as f:
                content = f.read()
            text_widget.delete('1.0', 'end')
            text_widget.insert('1.0', content)

    # ──────────────────────────────────────────────────────
    # MAIN ALIGNMENT
    # ──────────────────────────────────────────────────────
    def _run_alignment(self):
        username = self.username_var.get().strip()
        if not username:
            messagebox.showerror("Error", "Please enter your username.")
            return

        raw1 = self.seq1_text.get('1.0', 'end-1c').strip()
        raw2 = self.seq2_text.get('1.0', 'end-1c').strip()
        seq1 = clean_sequence(raw1)
        seq2 = clean_sequence(raw2)

        # Validate
        v1 = validate_sequence(seq1)
        v2 = validate_sequence(seq2)
        if not v1['valid']:
            messagebox.showerror("Invalid Sequence 1", v1['reason'])
            return
        if not v2['valid']:
            messagebox.showerror("Invalid Sequence 2", v2['reason'])
            return

        # Get scoring params
        try:
            match    = int(self.match_var.get())
            mismatch = int(self.mismatch_var.get())
            gap      = int(self.gap_var.get())
        except ValueError:
            messagebox.showerror("Error", "Scoring values must be integers.")
            return

        # Clear results
        for w in self.results_frame.winfo_children():
            w.destroy()

        # Run algorithm
        algo = self.algorithm_var.get()
        if algo == 'global':
            result = needleman_wunsch(seq1, seq2, match, mismatch, gap)
        else:
            result = smith_waterman(seq1, seq2, match, mismatch, gap)

        # Render results
        self._render_input_summary(seq1, seq2, result)
        self._render_matrix(result, seq1, seq2)
        self._render_alignment(result)
        self._render_stats(result)

        # Save to database
        save_alignment(
            username=username,
            algorithm=result['algorithm'],
            seq1=seq1, seq2=seq2,
            aligned1=result['aligned1'],
            aligned2=result['aligned2'],
            score=result['score'],
            identity=result['stats']['identity']
        )

        messagebox.showinfo("Done", "Alignment complete and saved!")

    # ──────────────────────────────────────────────────────
    # RENDER FUNCTIONS
    # ──────────────────────────────────────────────────────
    def _render_input_summary(self, seq1, seq2, result):
        body = self._result_card(f"Algorithm — {result['algorithm']}", "⚙️")

        for label, seq, color in [
            ("SEQUENCE 1", seq1, '#7ee787'),
            ("SEQUENCE 2", seq2, '#388bfd'),
        ]:
            tk.Label(body, text=label, font=('Courier', 8, 'bold'),
                     bg='#161b22', fg='#8b949e').pack(anchor='w')
            box = tk.Text(body, font=('Courier', 10), bg='#0d1117', fg=color,
                          height=2, relief='flat', wrap='char',
                          highlightbackground='#30363d', highlightthickness=1)
            box.insert('1.0', seq)
            box.config(state='disabled')
            box.pack(fill='x', pady=(2, 8))

        self._explanation_box(body, result['explanation'])

    def _render_matrix(self, result, seq1, seq2):
        body = self._result_card("Scoring Matrix", "📊")

        tk.Label(body,
                 text="Each cell shows the best alignment score up to that position.\n"
                      "Green = traceback path taken to find the optimal alignment.",
                 font=('Courier', 9), bg='#161b22', fg='#8b949e',
                 justify='left').pack(anchor='w', pady=(0, 8))

        matrix    = result['matrix']
        traceback = set(map(tuple, result['traceback']))

        # Limit display size so the window doesn't overflow
        max_display = 15
        m_rows = min(len(matrix),    max_display + 1)
        m_cols = min(len(matrix[0]), max_display + 1)

        grid_frame = tk.Frame(body, bg='#161b22')
        grid_frame.pack(anchor='w')

        cell_w = 5

        # Column headers (seq2 bases)
        tk.Label(grid_frame, text=' ' * (cell_w + 2),
                 font=('Courier', 9), bg='#161b22', fg='#8b949e'
                 ).grid(row=0, column=0)
        tk.Label(grid_frame, text='-'.center(cell_w),
                 font=('Courier', 9), bg='#161b22', fg='#8b949e'
                 ).grid(row=0, column=1)
        for j in range(min(len(seq2), m_cols - 1)):
            tk.Label(grid_frame, text=seq2[j].center(cell_w),
                     font=('Courier', 9, 'bold'), bg='#161b22', fg='#388bfd'
                     ).grid(row=0, column=j + 2)

        for i in range(m_rows):
            # Row header
            row_label = '-' if i == 0 else seq1[i - 1]
            color = '#7ee787' if i > 0 else '#8b949e'
            tk.Label(grid_frame, text=row_label.center(3),
                     font=('Courier', 9, 'bold'), bg='#161b22', fg=color
                     ).grid(row=i + 1, column=0)

            for j in range(m_cols):
                val = matrix[i][j]
                in_tb = (i, j) in traceback
                bg  = '#1a3a1a' if in_tb else '#0d1117'
                fg  = '#7ee787' if in_tb else '#c9d1d9'
                tk.Label(grid_frame, text=str(val).center(cell_w),
                         font=('Courier', 9), bg=bg, fg=fg,
                         relief='flat',
                         highlightbackground='#30363d', highlightthickness=1
                         ).grid(row=i + 1, column=j + 1, padx=1, pady=1)

        if len(result['matrix']) > max_display or len(result['matrix'][0]) > max_display:
            tk.Label(body,
                     text=f"⚠️ Matrix truncated to {max_display}×{max_display} for display. "
                          f"Full matrix used for alignment.",
                     font=('Courier', 8), bg='#161b22', fg='#d29922'
                     ).pack(anchor='w', pady=4)

    def _render_alignment(self, result):
        body = self._result_card("Alignment Result", "🔗")

        tk.Label(body, text="The three lines below show the aligned sequences.\n"
                            "| = match   · = mismatch   (space) = gap",
                 font=('Courier', 9), bg='#161b22', fg='#8b949e',
                 justify='left').pack(anchor='w', pady=(0, 8))

        # Display aligned sequences
        for label, seq, color in [
            ("SEQ 1", result['aligned1'],   '#7ee787'),
            ("     ", result['match_line'], '#8b949e'),
            ("SEQ 2", result['aligned2'],   '#388bfd'),
        ]:
            frame = tk.Frame(body, bg='#0d1117',
                             highlightbackground='#30363d', highlightthickness=1)
            frame.pack(fill='x', pady=1)
            tk.Label(frame, text=f"{label}  ", font=('Courier', 10, 'bold'),
                     bg='#0d1117', fg='#8b949e', width=6).pack(side='left', padx=6)
            tk.Label(frame, text=seq, font=('Courier', 10),
                     bg='#0d1117', fg=color).pack(side='left', padx=4, pady=4)

    def _render_stats(self, result):
        body  = self._result_card("Alignment Statistics", "📈")
        stats = result['stats']

        items = [
            ("Alignment Score",  result['score']),
            ("Alignment Length", stats['length']),
            ("Identity",         f"{stats['identity']}%"),
            ("Matches",          stats['matches']),
            ("Mismatches",       stats['mismatches']),
            ("Gaps",             stats['gaps']),
        ]

        frame = tk.Frame(body, bg='#161b22')
        frame.pack(fill='x')
        for i, (key, val) in enumerate(items):
            r, c = divmod(i, 3)
            box = tk.Frame(frame, bg='#0d1117',
                           highlightbackground='#30363d', highlightthickness=1)
            box.grid(row=r, column=c, padx=4, pady=4, sticky='ew', ipadx=8, ipady=6)
            tk.Label(box, text=str(val), font=('Courier', 14, 'bold'),
                     bg='#0d1117', fg='#58a6ff').pack()
            tk.Label(box, text=key, font=('Courier', 8),
                     bg='#0d1117', fg='#8b949e').pack()
        for c in range(3):
            frame.grid_columnconfigure(c, weight=1)

    # ──────────────────────────────────────────────────────
    # HISTORY WINDOW
    # ──────────────────────────────────────────────────────
    def _open_history(self):
        win = tk.Toplevel(self.root)
        win.title("Alignment History")
        win.geometry("1050x450")
        win.configure(bg='#0d1117')

        cols = ('ID', 'Username', 'Algorithm', 'Seq1 (preview)',
                'Seq2 (preview)', 'Score', 'Identity', 'Timestamp')
        tree = ttk.Treeview(win, columns=cols, show='headings', height=16)
        widths = [40, 110, 200, 160, 160, 60, 70, 160]
        for col, w in zip(cols, widths):
            tree.heading(col, text=col)
            tree.column(col, width=w)

        for rec in get_all_records():
            id_, user, algo, s1, s2, a1, a2, score, identity, ts = rec
            tree.insert('', 'end', values=(
                id_, user, algo,
                s1[:20] + '...' if len(s1) > 20 else s1,
                s2[:20] + '...' if len(s2) > 20 else s2,
                score, f"{identity}%", ts
            ))

        tree.pack(fill='both', expand=True, padx=10, pady=10)

        def delete_selected():
            sel = tree.selection()
            if not sel:
                messagebox.showwarning("Warning", "Select a record first.")
                return
            rid = tree.item(sel[0])['values'][0]
            if messagebox.askyesno("Confirm", f"Delete record {rid}?"):
                delete_record(rid)
                tree.delete(sel[0])

        tk.Button(win, text="🗑️ Delete Selected", command=delete_selected,
                  bg='#da3633', fg='white', font=('Courier', 10),
                  relief='flat', padx=10).pack(pady=(0, 10))


def main():
    root = tk.Tk()
    app = AlignmentGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
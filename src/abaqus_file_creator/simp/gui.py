"""Tkinter interface for generating a SIMP image mesh."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from abaqus_file_creator.simp.mesh import mesh_from_image, write_inp


def _default_image() -> str:
    sample = Path(__file__).resolve().parents[3] / "tests" / "SIMP" / "261217_example_1.png"
    return str(sample) if sample.is_file() else ""


class SimpMesherApp:
    def __init__(self, root: tk.Tk | None = None) -> None:
        self.root = root or tk.Tk()
        self.root.title("SIMP Image Mesher")
        self.root.resizable(False, False)

        self.image_var = tk.StringVar(value=_default_image())
        self.length_var = tk.StringVar()
        self.height_var = tk.StringVar()
        self.max_size_var = tk.StringVar()
        self.element_var = tk.StringVar(value="S4")
        self.output_var = tk.StringVar()

        frame = ttk.Frame(self.root, padding=12)
        frame.grid(sticky="nsew")
        frame.columnconfigure(1, weight=1)

        ttk.Label(frame, text="SIMP image (PNG)").grid(row=0, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(frame, textvariable=self.image_var, width=54).grid(row=0, column=1, sticky="ew", pady=4)
        ttk.Button(frame, text="Browse…", command=self._choose_image).grid(row=0, column=2, padx=(8, 0), pady=4)

        self._add_entry(frame, 1, "Solid length (x)", self.length_var)
        self._add_entry(frame, 2, "Solid height (y)", self.height_var)
        self._add_entry(frame, 3, "Maximum element size", self.max_size_var)

        ttk.Label(frame, text="Element type").grid(row=4, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Combobox(
            frame,
            textvariable=self.element_var,
            values=("S4", "S8R", "S8R5"),
            state="readonly",
            width=12,
        ).grid(row=4, column=1, sticky="w", pady=4)

        ttk.Label(frame, text="Output file").grid(row=5, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(frame, textvariable=self.output_var, width=54).grid(row=5, column=1, sticky="ew", pady=4)
        ttk.Button(frame, text="Browse…", command=self._choose_output).grid(row=5, column=2, padx=(8, 0), pady=4)

        ttk.Label(
            frame,
            text="Black pixels are meshed; white pixels are omitted. Mesh coordinates span the black-pixel bounds.",
            wraplength=520,
        ).grid(row=6, column=0, columnspan=3, sticky="w", pady=(8, 4))
        ttk.Button(frame, text="Create orphan mesh", command=self._generate).grid(
            row=7, column=0, columnspan=3, sticky="e", pady=(8, 0)
        )

    @staticmethod
    def _add_entry(frame: ttk.Frame, row: int, label: str, variable: tk.StringVar) -> None:
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(frame, textvariable=variable, width=18).grid(row=row, column=1, sticky="w", pady=4)

    def _choose_image(self) -> None:
        path = filedialog.askopenfilename(
            title="Select a SIMP image",
            filetypes=(("PNG images", "*.png"), ("All files", "*")),
        )
        if path:
            self.image_var.set(path)
            if not self.output_var.get():
                self.output_var.set(str(Path(path).with_suffix(".inp")))

    def _choose_output(self) -> None:
        path = filedialog.asksaveasfilename(
            title="Save Abaqus orphan mesh",
            defaultextension=".inp",
            filetypes=(("Abaqus input files", "*.inp"),),
        )
        if path:
            self.output_var.set(path)

    def _generate(self) -> None:
        try:
            image = Path(self.image_var.get()).expanduser()
            output_text = self.output_var.get().strip()
            if not output_text:
                output_text = str(image.with_suffix(".inp"))
            mesh = mesh_from_image(
                image,
                float(self.length_var.get()),
                float(self.height_var.get()),
                float(self.max_size_var.get()),
                self.element_var.get(),
            )
            output = write_inp(mesh, output_text)
        except (OSError, ValueError, OverflowError) as error:
            messagebox.showerror("Could not create mesh", str(error), parent=self.root)
            return
        messagebox.showinfo(
            "Mesh created",
            f"Saved {len(mesh.elements):,} elements and {len(mesh.nodes):,} nodes to:\n{output}",
            parent=self.root,
        )

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    SimpMesherApp().run()

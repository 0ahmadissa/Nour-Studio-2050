from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk
from PIL import Image
from editor_engine import (
    add_watermark,
    apply_adjustments,
    apply_mood_2050,
    smart_skin_smooth,
    fit_story_with_blur,
)


class NourStudioApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("استوديو نور | Nour Studio")
        self.geometry("1120x680")
        self.minsize(980, 620)

        self.font_title = ("Segoe UI", 20, "bold")
        self.font_section = ("Segoe UI", 14, "bold")
        self.font_body = ("Segoe UI", 13)

        self.current_image_path: str | None = None
        self.original_image: Image.Image | None = None
        self.processed_image: Image.Image | None = None
        self.logo_path: str = ""

        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_rowconfigure(1, weight=1)

        # الشريط العلوي
        header = ctk.CTkFrame(self, height=64, corner_radius=0)
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="✨ استوديو نور لتعديل صور الأعراس",
            font=self.font_title,
        ).grid(row=0, column=1, padx=20, pady=15, sticky="e")

        ctk.CTkButton(
            header,
            text="تعديل مجلد كامل (Batch)",
            font=self.font_body,
            fg_color="#8B5CF6",
            hover_color="#7C3AED",
            command=self.batch_process_folder,
        ).grid(row=0, column=0, padx=20, pady=15, sticky="w")

        # منطقة المعاينة (يسار)
        preview_frame = ctk.CTkFrame(self, corner_radius=12)
        preview_frame.grid(row=1, column=0, padx=(16, 8), pady=16, sticky="nsew")
        preview_frame.grid_rowconfigure(0, weight=1)
        preview_frame.grid_columnconfigure(0, weight=1)

        self.preview_label = ctk.CTkLabel(
            preview_frame,
            text="اختاري صورة من القائمة الجانبية لبدء التعديل ✨",
            font=("Segoe UI", 16),
            text_color="#9CA3AF",
        )
        self.preview_label.grid(row=0, column=0, padx=20, pady=20)

        # لوحة التحكم الجانبية (يمين)
        sidebar = ctk.CTkScrollableFrame(self, width=320, corner_radius=12)
        sidebar.grid(row=1, column=1, padx=(8, 16), pady=16, sticky="ns")
        sidebar.grid_columnconfigure(0, weight=1)

        # أزرار الملفات الأساسية
        ctk.CTkButton(
            sidebar,
            text="📂 فتح صورة للتعديل",
            font=self.font_section,
            height=38,
            command=self.open_single_image,
        ).pack(fill="x", padx=12, pady=(12, 6))

        ctk.CTkButton(
            sidebar,
            text="💾 حفظ الصورة المعدّلة",
            font=self.font_section,
            height=38,
            fg_color="#10B981",
            hover_color="#059669",
            command=self.save_single_image,
        ).pack(fill="x", padx=12, pady=(0, 14))

        # الفلاتر الجاهزة
        ctk.CTkLabel(sidebar, text="فلاتر الأعراس الجاهزة", font=self.font_section).pack(anchor="e", padx=14, pady=(6, 4))
        self.preset_var = ctk.StringVar(value="بدون فلتر")
        self.preset_menu = ctk.CTkOptionMenu(
            sidebar,
            values=["بدون فلتر", "Bright & Airy", "Warm Romance", "Classic B&W"],
            variable=self.preset_var,
            font=self.font_body,
            command=lambda _: self.update_preview(),
        )
        self.preset_menu.pack(fill="x", padx=12, pady=(0, 14))

        # أشرطة التعديل اليدوي
        self.brightness_slider = self._add_slider(sidebar, "السطوع (Brightness)", 0.5, 1.5, 1.0)
        self.contrast_slider = self._add_slider(sidebar, "التباين (Contrast)", 0.5, 1.5, 1.0)
        self.color_slider = self._add_slider(sidebar, "تشبع الألوان (Color)", 0.0, 1.8, 1.0)
        self.sharpness_slider = self._add_slider(sidebar, "الحدة (Sharpness)", 0.5, 2.0, 1.0)

        # قسم الشعار
        ctk.CTkLabel(sidebar, text="الشعار / التوقيع (Watermark)", font=self.font_section).pack(anchor="e", padx=14, pady=(14, 4))
        ctk.CTkButton(
            sidebar,
            text="🏷️ اختيار ملف الشعار (PNG)",
            font=self.font_body,
            fg_color="#374151",
            hover_color="#4B5563",
            command=self.choose_logo,
        ).pack(fill="x", padx=12, pady=4)

        self.logo_status = ctk.CTkLabel(sidebar, text="لم يتم اختيار شعار", font=("Segoe UI", 11), text_color="#9CA3AF")
        self.logo_status.pack(anchor="e", padx=14, pady=(0, 10))

        # زر إعادة الضبط
        ctk.CTkButton(
            sidebar,
            text="↺ إعادة ضبط التعديلات",
            font=self.font_body,
            fg_color="transparent",
            border_width=1,
            command=self.reset_controls,
        ).pack(fill="x", padx=12, pady=(8, 16))

    def _add_slider(self, parent, title: str, min_val: float, max_val: float, default: float) -> ctk.CTkSlider:
        ctk.CTkLabel(parent, text=title, font=self.font_body).pack(anchor="e", padx=14, pady=(6, 0))
        slider = ctk.CTkSlider(
            parent,
            from_=min_val,
            to=max_val,
            number_of_steps=100,
            command=lambda _: self.update_preview(),
        )
        slider.set(default)
        slider.pack(fill="x", padx=12, pady=(2, 8))
        return slider

    def open_single_image(self) -> None:
        path = filedialog.askopenfilename(
            title="اختر صورة",
            filetypes=[("ملفات الصور", "*.jpg *.jpeg *.png *.webp")],
        )
        if not path:
            return
        self.current_image_path = path
        self.original_image = Image.open(path).convert("RGB")
        self.update_preview()

    def choose_logo(self) -> None:
        path = filedialog.askopenfilename(
            title="اختر شعار المصورة",
            filetypes=[("PNG Images", "*.png"), ("All Images", "*.png *.jpg *.jpeg")],
        )
        if path:
            self.logo_path = path
            self.logo_status.configure(text=f"الشعار: {Path(path).name}", text_color="#34D399")
            self.update_preview()

    def _process_pil_image(self, img: Image.Image) -> Image.Image:
        result = apply_wedding_preset(img, self.preset_var.get())
        result = apply_adjustments(
            result,
            brightness=self.brightness_slider.get(),
            contrast=self.contrast_slider.get(),
            color=self.color_slider.get(),
            sharpness=self.sharpness_slider.get(),
        )
        if self.logo_path:
            result = add_watermark(result, self.logo_path)
        return result

    def update_preview(self) -> None:
        if self.original_image is None:
            return

        # تسريع المعاينة على نسخة مصغرة ثم تطبيق التعديل الكامل عند الحفظ
        preview_copy = self.original_image.copy()
        preview_copy.thumbnail((720, 560), Image.Resampling.LANCZOS)
        edited_preview = self._process_pil_image(preview_copy)

        ctk_img = ctk.CTkImage(
            light_image=edited_preview,
            dark_image=edited_preview,
            size=edited_preview.size,
        )
        self.preview_label.configure(image=ctk_img, text="")
        self.preview_label.image = ctk_img

    def reset_controls(self) -> None:
        self.preset_var.set("بدون فلتر")
        self.brightness_slider.set(1.0)
        self.contrast_slider.set(1.0)
        self.color_slider.set(1.0)
        self.sharpness_slider.set(1.0)
        self.update_preview()

    def save_single_image(self) -> None:
        if self.original_image is None or not self.current_image_path:
            messagebox.showwarning("تنبيه", "يرجى فتح صورة أولاً قبل الحفظ.")
            return

        src = Path(self.current_image_path)
        save_path = filedialog.asksaveasfilename(
            title="حفظ الصورة المعدّلة",
            initialdir=str(src.parent),
            initialfile=f"{src.stem}_NourStudio.jpg",
            defaultextension=".jpg",
            filetypes=[("JPEG", "*.jpg"), ("PNG", "*.png")],
        )
        if not save_path:
            return

        full_res_edited = self._process_pil_image(self.original_image.copy())
        full_res_edited.save(save_path, quality=95)
        messagebox.showinfo("تم الحفظ", "تم حفظ الصورة بجودة عالية بنجاح! ✨")

    def batch_process_folder(self) -> None:
        folder = filedialog.askdirectory(title="اختر مجلد صور العرس لتعديلها دفعة واحدة")
        if not folder:
            return

        src_dir = Path(folder)
        out_dir = src_dir / "Nour_Edited"
        out_dir.mkdir(exist_ok=True)

        images = [
            p for p in src_dir.iterdir()
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
        ]
        if not images:
            messagebox.showwarning("تنبيه", "لم يتم العثور على صور داخل المجلد المختار.")
            return

        for idx, img_path in enumerate(images, start=1):
            with Image.open(img_path) as im:
                edited = self._process_pil_image(im.convert("RGB"))
                edited.save(out_dir / f"Nour_Wedding_{idx:03d}.jpg", quality=95)

        messagebox.showinfo(
            "اكتملت المعالجة الجماعية",
            f"تم تعديل {len(images)} صورة وحفظها داخل المجلد:\n{out_dir}",
        )


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = NourStudioApp()
    app.mainloop()
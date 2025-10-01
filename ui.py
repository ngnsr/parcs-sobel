import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image
import base64
import os

def encode_image():
    input_path = filedialog.askopenfilename(title="Select image to encode")
    if not input_path:
        return
    output_path = filedialog.asksaveasfilename(title="Save as", defaultextension=".txt")
    if not output_path:
        return

    try:
        img = Image.open(input_path).convert("L")
        w, h = img.size
        pixels = list(img.getdata())

        # Create ASCII PGM
        pgm_lines = ["P2", f"{w} {h}", "255"]
        for i in range(h):
            row = pixels[i*w:(i+1)*w]
            pgm_lines.append(" ".join(str(p) for p in row))
        pgm_str = "\n".join(pgm_lines)

        # Base64 encode
        b64 = base64.b64encode(pgm_str.encode()).decode()
        with open(output_path, "w") as f:
            f.write(b64)

        messagebox.showinfo("Success", f"Image encoded to base64 PGM: {output_path}")
    except Exception as e:
        messagebox.showerror("Error", str(e))

def decode_image():
    input_path = filedialog.askopenfilename(title="Select base64 PGM text file")
    if not input_path:
        return
    output_path = filedialog.asksaveasfilename(title="Save as", defaultextension=".png")
    if not output_path:
        return

    try:
        with open(input_path, "r") as f:
            b64_data = f.read()

        try:
            pgm_str = base64.b64decode(b64_data).decode('ascii')
        except Exception:
            # if it fails, assume plain PGM
            pgm_str = b64_data

        tmp_file = "tmp_decode.pgm"
        with open(tmp_file, "w") as f:
            f.write(pgm_str)

        img = Image.open(tmp_file)
        img.save(output_path)
        os.remove(tmp_file)

        messagebox.showinfo("Success", f"Decoded image saved to: {output_path}")
    except Exception as e:
        messagebox.showerror("Error", str(e))

root = tk.Tk()
root.title("PGM Base64 Encoder/Decoder")
root.geometry("400x150")

tk.Button(root, text="Encode Image → Base64 PGM", command=encode_image, width=30, height=2).pack(pady=10)
tk.Button(root, text="Decode Base64 PGM → Image", command=decode_image, width=30, height=2).pack(pady=10)

root.mainloop()


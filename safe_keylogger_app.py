# safe_keylogger_with_upload.py
# Records keystrokes only while the app window is focused (consented testing).
# Adds "Upload" functionality: local copy to uploads/ or HTTP POST to an endpoint.
# NOT a system-wide keylogger.

import tkinter as tk
from tkinter import messagebox, filedialog
from datetime import datetime
import os
import shutil

# Optional: for HTTP upload. Install requests if using remote upload.
try:
    import requests
except Exception:
    requests = None

# --- CONFIG ---
# If you want remote upload, set to your endpoint (e.g., "https://example.com/upload")
# Keep as None to disable remote uploading.
UPLOAD_URL = None

# Local uploads directory (will be created if missing)
LOCAL_UPLOAD_DIR = "uploads"

class InAppKeyLogger:
    def __init__(self, root):
        self.root = root
        root.title("In-App Keystroke Logger (Consent Required)")
        root.geometry("560x360")

        self.log = []
        self.logging = False
        self.output_path = None

        tk.Label(root, text="This app records keys only while this window is focused.\nUse it only with explicit consent.", pady=10).pack()
        self.status_label = tk.Label(root, text="Status: Idle")
        self.status_label.pack()

        btn_frame = tk.Frame(root)
        btn_frame.pack(pady=8)
        tk.Button(btn_frame, text="Choose output file", command=self.choose_file).grid(row=0, column=0, padx=4)
        tk.Button(btn_frame, text="Start logging", command=self.start_logging).grid(row=0, column=1, padx=4)
        tk.Button(btn_frame, text="Stop & save", command=self.stop_and_save).grid(row=0, column=2, padx=4)
        tk.Button(btn_frame, text="Upload saved log", command=self.upload_saved_log).grid(row=0, column=3, padx=4)

        self.textbox = tk.Text(root, height=12, state="disabled")
        self.textbox.pack(fill="both", expand=True, padx=8, pady=8)

        # Bind only to this window
        root.bind("<Key>", self.on_key)

        # Ensure local upload dir exists
        os.makedirs(LOCAL_UPLOAD_DIR, exist_ok=True)

    def choose_file(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt",
                                            filetypes=[("Text files","*.txt"), ("All files","*.*")])
        if path:
            self.output_path = path
            self.status("Output file: " + path)

    def start_logging(self):
        if not self.output_path:
            messagebox.showwarning("Pick file", "Please choose an output file first.")
            return
        self.logging = True
        self.log.clear()
        self.status("Logging started — window must remain focused.")
        self.append_text("--- Logging started at {} ---\n".format(datetime.now().isoformat()))

    def stop_and_save(self):
        if not self.logging:
            self.status("Not currently logging.")
            return
        self.logging = False
        self.append_text("--- Logging stopped at {} ---\n".format(datetime.now().isoformat()))
        try:
            with open(self.output_path, "a", encoding="utf-8") as f:
                for timestamp, keys in self.log:
                    f.write(f"{timestamp}\t{keys}\n")
            messagebox.showinfo("Saved", f"Keystrokes appended to {self.output_path}")
            self.status("Saved to " + self.output_path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file: {e}")

    def upload_saved_log(self):
        # Ensure there's a saved file to upload
        if not self.output_path or not os.path.exists(self.output_path):
            msg = "No saved log file found. Choose an output file and save logs first."
            messagebox.showwarning("No file", msg)
            self.status(msg)
            return

        # Offer upload options: local copy or remote (if UPLOAD_URL configured)
        choice = None
        if UPLOAD_URL:
            choice = messagebox.askquestion("Upload", "Upload to remote server?\n\nYes = Remote HTTP POST\nNo = Local upload to 'uploads/' folder")
        else:
            # Only local available
            if not requests:
                # requests not installed, but remote disabled anyway (UPLOAD_URL None)
                choice = "no"
            else:
                choice = "no"

        if choice in ("yes", "Yes"):
            self._upload_remote(self.output_path)
        else:
            self._upload_local(self.output_path)

    def _upload_local(self, filepath):
        try:
            dest = os.path.join(LOCAL_UPLOAD_DIR, os.path.basename(filepath))
            # If same filename exists, add timestamp
            if os.path.exists(dest):
                base, ext = os.path.splitext(dest)
                dest = f"{base}_{int(datetime.now().timestamp())}{ext}"
            shutil.copy2(filepath, dest)
            messagebox.showinfo("Uploaded Locally", f"Log copied to: {dest}")
            self.status("Uploaded locally to " + dest)
        except Exception as e:
            messagebox.showerror("Upload Failed", f"Local upload failed: {e}")
            self.status("Local upload failed")

    def _upload_remote(self, filepath):
        if UPLOAD_URL is None:
            messagebox.showwarning("Not configured", "Remote upload URL not configured.")
            return
        if requests is None:
            messagebox.showwarning("Requests missing", "The 'requests' library is required for remote upload. Install it via 'pip install requests'.")
            return

        try:
            with open(filepath, "rb") as f:
                files = {"file": (os.path.basename(filepath), f)}
                # Example: server expects multipart/form-data with key 'file'
                resp = requests.post(UPLOAD_URL, files=files, timeout=30)
            if resp.status_code in (200, 201):
                messagebox.showinfo("Upload Successful", f"Remote upload successful (status {resp.status_code})")
                self.status(f"Remote upload OK ({resp.status_code})")
            else:
                messagebox.showerror("Upload Failed", f"Server returned status {resp.status_code}\nResponse: {resp.text}")
                self.status(f"Remote upload failed ({resp.status_code})")
        except Exception as e:
            messagebox.showerror("Upload Error", f"Error uploading file: {e}")
            self.status("Remote upload error")

    def on_key(self, event):
        # Only record when logging is enabled
        if not self.logging:
            return
        key_descr = event.keysym  # readable key name
        timestamp = datetime.now().isoformat()
        self.log.append((timestamp, key_descr))
        self.append_text(f"{timestamp} - {key_descr}\n")

    def append_text(self, text):
        self.textbox.configure(state="normal")
        self.textbox.insert("end", text)
        self.textbox.see("end")
        self.textbox.configure(state="disabled")

    def status(self, msg):
        self.status_label.config(text="Status: " + msg)


if __name__ == "__main__":
    root = tk.Tk()
    app = InAppKeyLogger(root)
    root.mainloop()

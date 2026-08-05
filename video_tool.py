import customtkinter as ctk
import yt_dlp
from yt_dlp.networking.impersonate import ImpersonateTarget
import threading
import os
from tkinter import filedialog
import re

# Add ffmpeg to PATH if winget installed
ffmpeg_path = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg.Essentials_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-essentials_build\bin")
if os.path.exists(ffmpeg_path) and ffmpeg_path not in os.environ.get("PATH", ""):
    os.environ["PATH"] += os.pathsep + ffmpeg_path

# --- Modern Theme ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

BG_COLOR = "#0f172a"
PANEL_COLOR = "#1e293b"
ACCENT_COLOR = "#3b82f6"
HOVER_COLOR = "#2563eb"
TEXT_COLOR = "#f8fafc"

app = ctk.CTk()
app.title("Ultra-Smooth Video Downloader Pro")
app.geometry("800x450")
app.configure(fg_color=BG_COLOR)
app.grid_columnconfigure(0, weight=1)
app.grid_rowconfigure(1, weight=1)

# Header
header_frame = ctk.CTkFrame(app, fg_color="transparent")
header_frame.grid(row=0, column=0, pady=(20, 10), sticky="ew")
header_frame.grid_columnconfigure(0, weight=1)
ctk.CTkLabel(header_frame, text="⚡ Smooth Video Downloader", font=("Inter", 28, "bold"), text_color=TEXT_COLOR).grid(row=0, column=0)

# Main Panel
main_panel = ctk.CTkFrame(app, fg_color=PANEL_COLOR, corner_radius=15)
main_panel.grid(row=1, column=0, padx=30, pady=10, sticky="nsew")
main_panel.grid_columnconfigure(0, weight=1)

# URL Input
ctk.CTkLabel(main_panel, text="🔗 Video URL:", font=("Inter", 14, "bold")).grid(row=0, column=0, padx=20, pady=(20, 5), sticky="w")
url_entry = ctk.CTkEntry(main_panel, height=45, placeholder_text="Paste YouTube, TikTok, Facebook link here...", font=("Inter", 12))
url_entry.grid(row=1, column=0, padx=20, pady=5, sticky="ew")

# Format Options
opt_frame = ctk.CTkFrame(main_panel, fg_color="transparent")
opt_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
opt_frame.grid_columnconfigure((0, 1), weight=1)

format_var = ctk.StringVar(value="video")
ctk.CTkRadioButton(opt_frame, text="🎬 High Quality Video (MP4)", variable=format_var, value="video", font=("Inter", 13, "bold")).grid(row=0, column=0, sticky="w")
ctk.CTkRadioButton(opt_frame, text="🎵 Audio Only (MP3)", variable=format_var, value="audio", font=("Inter", 13, "bold")).grid(row=0, column=1, sticky="w")

# Progress UI
progress_frame = ctk.CTkFrame(main_panel, fg_color="#0f172a", corner_radius=10)
progress_frame.grid(row=3, column=0, padx=20, pady=20, sticky="ew")
progress_frame.grid_columnconfigure(0, weight=1)

status_label = ctk.CTkLabel(progress_frame, text="Waiting for URL...", font=("Inter", 12), text_color="#94a3b8")
status_label.grid(row=0, column=0, pady=(10, 5))

progress_bar = ctk.CTkProgressBar(progress_frame, height=15, progress_color="#10b981")
progress_bar.set(0)
progress_bar.grid(row=1, column=0, padx=20, pady=(5, 10), sticky="ew")

stats_label = ctk.CTkLabel(progress_frame, text="", font=("Courier", 11), text_color="#10b981")
stats_label.grid(row=2, column=0, pady=(0, 10))

def update_ui_progress(d):
    if d['status'] == 'downloading':
        try:
            percent_str = d.get('_percent_str', '0%').strip()
            clean_percent = re.sub(r'\x1b\[[0-9;]*m', '', percent_str)
            p = float(clean_percent.replace('%','')) / 100.0
            
            speed = d.get('_speed_str', 'N/A').strip()
            speed = re.sub(r'\x1b\[[0-9;]*m', '', speed)
            
            eta = d.get('_eta_str', 'N/A').strip()
            eta = re.sub(r'\x1b\[[0-9;]*m', '', eta)
            
            app.after(0, lambda: progress_bar.set(p))
            app.after(0, lambda: status_label.configure(text=f"Downloading... {clean_percent}"))
            app.after(0, lambda: stats_label.configure(text=f"Speed: {speed} | ETA: {eta}"))
        except:
            pass
    elif d['status'] == 'finished':
        app.after(0, lambda: progress_bar.set(1.0))
        app.after(0, lambda: status_label.configure(text="✅ Download Finished! Processing...", text_color="#10b981"))
        app.after(0, lambda: stats_label.configure(text=""))

class RenamePostProcessor(yt_dlp.postprocessor.PostProcessor):
    def run(self, info):
        filepath = info.get("filepath")
        if filepath and os.path.exists(filepath):
            # Remove any bracketed IDs at the end of the filename (like [20055160840584430])
            new_filepath = re.sub(r' \[[a-zA-Z0-9_-]+\](?=\.[^.]+$)', '', filepath)
            if new_filepath != filepath:
                if os.path.exists(new_filepath):
                    try:
                        os.remove(new_filepath)
                    except:
                        pass
                try:
                    os.rename(filepath, new_filepath)
                    info["filepath"] = new_filepath
                except Exception as e:
                    print(f"Failed to rename: {e}")
        return [], info

def start_download():
    url = url_entry.get().strip()
    if not url:
        status_label.configure(text="❌ Please paste a URL first!", text_color="#ef4444")
        return
        
    downloads_folder = os.path.join(os.path.expanduser('~'), 'Downloads')
    output_folder = filedialog.askdirectory(title="Select Save Folder", mustexist=False, initialdir=downloads_folder)
    if not output_folder: return
    
    if not os.path.exists(output_folder):
        os.makedirs(output_folder, exist_ok=True)
    
    btn_download.configure(state="disabled", text="⏳ Downloading...")
    status_label.configure(text="🔍 Fetching metadata...", text_color="#f8fafc")
    progress_bar.set(0)
    stats_label.configure(text="")
    
    is_audio = (format_var.get() == "audio")
    
    def download_thread():
        try:
            ydl_opts = {
                'outtmpl': os.path.join(output_folder, '%(title)s.%(ext)s'),
                'progress_hooks': [update_ui_progress],
                'impersonate': ImpersonateTarget(client='chrome'),
                'quiet': True,
                'no_warnings': True,
                'noplaylist': True
            }
            
            if is_audio:
                ydl_opts.update({
                    'format': 'bestaudio/best',
                    'postprocessors': [{
                        'key': 'FFmpegExtractAudio',
                        'preferredcodec': 'mp3',
                        'preferredquality': '192',
                    }]
                })
            else:
                ydl_opts.update({
                    # Cap at 1080p for small file size but high quality!
                    'format': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<=1080]+bestaudio/best[height<=1080]/bestvideo+bestaudio/best',
                    'merge_output_format': 'mp4'
                })
                
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.add_post_processor(RenamePostProcessor())
                ydl.download([url])
                
            app.after(0, lambda: status_label.configure(text=f"🎉 Successfully saved to: {output_folder}", text_color="#10b981"))
        except Exception as e:
            app.after(0, lambda: status_label.configure(text=f"❌ Error: {e}", text_color="#ef4444"))
        finally:
            app.after(0, lambda: btn_download.configure(state="normal", text="⬇️ Start Download"))
            
    threading.Thread(target=download_thread, daemon=True).start()

btn_download = ctk.CTkButton(main_panel, text="⬇️ Start Download", font=("Inter", 16, "bold"), height=50, fg_color="#10b981", hover_color="#059669", command=start_download)
btn_download.grid(row=4, column=0, padx=20, pady=(0, 20), sticky="ew")

app.mainloop()
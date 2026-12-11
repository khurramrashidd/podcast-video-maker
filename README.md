# 🎙️ Podcast Video Maker

**Turn your podcast audio into a YouTube video with one command.**

You give it:

- 🎧 your audio recording
- 🔢 an episode number
- 📝 a title

It gives you back:

- 🖼️ a **thumbnail image** (1920×1080), ready for YouTube
- 🎬 a **video** (MP4) with your audio and a waveform that moves with your voice

No video editing skills needed.

![Example thumbnail](examples/example_thumbnail.png)

---

## 📋 What you need

| You need | Why | How to get it |
|---|---|---|
| **Python** (3.8 or newer) | Runs the tool | Download from [python.org](https://www.python.org/downloads/). On Windows, tick **"Add Python to PATH"** while installing. |
| **Pillow** | Draws the images | Installed in Step 2 below |
| **FFmpeg** | Makes the video | See Step 3 below. You can skip it if you only want thumbnails. |

---

## 🚀 Setup (one time only)

### Step 1: Download this project

Click the green **Code** button at the top of this page, then **Download ZIP**, and unzip it.

Or, if you use Git:

```bash
git clone https://github.com/khurramrashidd/podcast-video-maker.git
```

### Step 2: Install Pillow

Open a terminal **inside the project folder** and run:

```bash
pip install -r requirements.txt
```

> 💡 **How to open a terminal in a folder on Windows:** open the folder, click the address bar at the top, type `cmd` and press Enter.

### Step 3: Install FFmpeg (only needed for videos)

| Your computer | Run this |
|---|---|
| Windows | `winget install Gyan.FFmpeg` |
| Mac | `brew install ffmpeg` |
| Linux | `sudo apt install ffmpeg` |

⚠️ **After installing, close the terminal and open a new one.** Otherwise it won't find FFmpeg.

Setup done! ✅

---

## 🎬 Make an episode

### 1. Put your audio file in the project folder

For example: `episode1.mp3` (MP3, WAV and M4A all work).

### 2. Run one command

```bash
python podcast_video_maker.py --ep 1 --title "Every Journey Has a Beginning" --category "History" --audio episode1.mp3
```

### 3. Find your files in the `output` folder

| File | What it is |
|---|---|
| `..._thumbnail.png` | Upload this as your YouTube **thumbnail** |
| `....mp4` | Upload this as your YouTube **video** |
| `..._videoframe.png` | The background used inside the video (you can ignore it) |

That's it! 🎉 For your next episode, change only the number, title and audio file.

---

## ✏️ What each part of the command means

| Part | Required? | Example | What it does |
|---|---|---|---|
| `--ep` | ✅ Yes | `--ep 1` | Episode number. Shows as **EPISODE 001**. |
| `--title` | ✅ Yes | `--title "My Title"` | Episode title. Long titles shrink to fit automatically. |
| `--category` | Optional | `--category "Science"` | A small coloured label above the number |
| `--audio` | Optional | `--audio ep1.mp3` | Your recording. **Leave it out to make only the thumbnail.** |
| `--config` | Optional | `--config my_config.json` | Use a different branding file |
| `--out` | Optional | `--out videos` | Save files to a different folder |
| `--ffmpeg` | Optional | `--ffmpeg "C:\ffmpeg\bin\ffmpeg.exe"` | Only if FFmpeg isn't found automatically |

> 💡 Always put titles in **"quotes"**, especially when they contain spaces.

**Only want the thumbnail?** Leave out `--audio`:

```bash
python podcast_video_maker.py --ep 2 --title "Why Do We Dream?"
```

---

## 🎨 Add your own logo and colours

All branding lives in **`config.json`**. Open it with any text editor (Notepad is fine).

### Change the logo

1. Copy your logo into the project folder, for example `my_logo.png`.
2. In `config.json`, change:
   ```json
   "logo": "my_logo.png",
   ```

> 💡 A logo with a **transparent background (PNG)** looks best.
> If your logo has a **white background**, set `"logo_remove_white_background": true` and the white will be removed for you.

### Change the show name

```json
"show_name": "My Awesome Podcast",
```

The name appears under your logo. If your logo **already shows the name**, hide the extra text:

```json
"show_name_under_logo": false,
```

### Change the colours

Use any colour code (find codes at [htmlcolorcodes.com](https://htmlcolorcodes.com/)):

| Setting | Colours this part |
|---|---|
| `title` | The big episode title |
| `episode` | The "EPISODE 001" text |
| `accent` | The category label and the small line under the title |
| `pill_text` | The text inside the category label |
| `show_name` | Your show name under the logo |
| `background_center` / `background_edge` | The soft background gradient |
| `decor_1` / `decor_2` | The faint circles and dots in the background |
| `waveform` | The moving sound wave in the video |

### Other settings

| Setting | Example | What it does |
|---|---|---|
| `episode_label` | `"EP"` or `"PART"` | The word before the number |
| `number_digits` | `3` | `3` shows **001**, `1` shows **1** |
| `decorations` | `false` | Turns off the background circles and dots |

> 💡 **Tip:** keep your personal settings in a file called `my_config.json` and use `--config my_config.json`. That file is ignored by Git, so your logo settings stay private.

---

## ❓ Common problems

**"Audio file not found"**
Make sure the audio file is in the project folder, or give its full path in quotes:
`--audio "C:\Users\me\Desktop\episode1.mp3"`

**"No suitable FFmpeg found"**
1. Install FFmpeg (Step 3).
2. Close **all** terminals and open a new one.
3. Still not working? Give the path yourself with `--ffmpeg "path\to\ffmpeg.exe"`.

**It used an old FFmpeg**
The tool shows `Using ffmpeg: ...` so you can check. Old versions (older than 4.4) are skipped automatically. To see every FFmpeg on your computer, run `where ffmpeg` (Windows) or `which -a ffmpeg` (Mac/Linux).

**"python is not recognized"**
Reinstall Python and tick **"Add Python to PATH"**, or try `py` instead of `python`.

---

## ⚙️ How it works (for the curious)

1. **Pillow** draws the image: background, logo, category label, episode number and title.
2. **FFmpeg** turns your audio into a moving waveform and places it on the image.
3. Everything is saved as an MP4 video (H.264 + AAC) that YouTube accepts directly.

---

## 📄 License

[MIT](LICENSE): free to use, change and share.
The included Poppins font is under the [SIL Open Font License](assets/fonts/OFL.txt).

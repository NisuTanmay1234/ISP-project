"""Compose app.webm + streamlit.webm (from record.js) + an end card into a captioned 1280x720 H.264 MP4.
Captions are burned in with ffmpeg's libass (needs ffmpeg and the Inter font).
    python3 scripts/demo_video/make_video.py docs/demo/golden-hour-demo-3min.mp4
"""
import json, os, subprocess, sys, pathlib, tempfile
D = pathlib.Path(os.environ.get("GHA_VIDEO_DIR") or pathlib.Path(tempfile.gettempdir()) / "gha-demo-video")
OUT = sys.argv[1] if len(sys.argv) > 1 else str(D / "demo-3min.mp4")
cues = json.loads((D / "cues.json").read_text())

def dur(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(D / f)]).decode())

DA, DB, DC = dur("app.webm"), dur("streamlit.webm"), 6.0

CAP = {
    "intro": ("Golden Hour Assistant", "Helps someone who has just lost money to a UPI scam act in the first hour, then follow the case through. A 3-minute demo on a made-up case: no real people, accounts or numbers."),
    "call1930": ("1 · “Call 1930 now” comes first", "The national cyber-crime helpline: free, 24 hours. One tap opens the phone's dialler. No tick box and no gate: the assistant is one tap away too."),
    "hindi": ("English or Hindi", "One tap on the language button switches every screen to Hindi, and back."),
    "talk": ("2 · Tell PaiseBodyguard what happened", "Typed or spoken, in English, Hindi or Hinglish. One question at a time, urgent advice first."),
    "otp": ("An OTP is hidden at once", "The victim typed an OTP by mistake: it is replaced with •••• and never kept. From one message the assistant noted the amount, bank, UPI ID, scam type and time."),
    "questions": ("It asks only what is missing", "The UTR, whether they were threatened, the caller's number, a name. Then: what to do today."),
    "review": ("3 · Check your details", "An incident summary to review and edit. Fields to confirm are marked, and the story keeps the OTP hidden. Nothing moves on until the person presses Confirm."),
    "step2": ("4 · What to do now", "Advice for this kind of scam and how urgent it is, with rules from the dated rulebook."),
    "step3": ("5 · Add proof", "Upload a payment screenshot (read on this computer), paste the bank SMS, or try a synthetic example: here, a sample HDFC debit SMS."),
    "step4": ("6 · Is this right?", "What was read sits beside the evidence, with the account number masked (**7730). Each highlighted field is confirmed with a real tap."),
    "step5": ("7 · Report it: the 1930 call script", "What to say on a 1930 call, or the cybercrime.gov.in route. The acknowledgement number is optional and can be added later."),
    "companion": ("Call companion", "On the call, tick each detail as it is read out. The ticks help; they never block."),
    "officer": ("“What did the officer tell you?”", "Saved with the case, long numbers masked to the last 4 digits. The call itself is never recorded."),
    "step6": ("8 · Documents that pass the checks", "NCRP complaint fields and a bank dispute letter, checked in code and by a separate checker for the confirmed amount, UTR and unsafe wording. The person opens both and confirms."),
    "step7": ("9 · The case and its deadlines", "A case ID, what to do by when and what the bank must do, worked out in code from the rulebook, never guessed."),
    "letters": ("Restoration claim and escalation letter", "Drafted for the person to approve: a claim to restore money put on hold, and an escalation if the bank does not reply in time."),
    "summary": ("Download the case summary", "A plain-text summary to keep. The app never files, calls, moves money, asks for an OTP or promises recovery."),
    "st-home": ("10 · The same flow on Streamlit", "app.py runs the same agents as the web app, with Call 1930 first. Ready for Streamlit Community Cloud, no keys needed."),
    "st-form": ("What happened? → Add proof", "A few short answers, then a synthetic sample case."),
    "st-check": ("Is this right? → Report it", "Confirm the details against the SMS, then the 1930 call script."),
}
SKIP = {"story", "st-proof", "st-report", "end-app", "end-st"}

def ts(t):
    t = max(0.0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def events(lst, offset, end, margin_l):
    lst = [c for c in lst if c["key"] not in SKIP]
    out = []
    for i, c in enumerate(lst):
        a = offset + (0 if i == 0 else c["t"])
        b = offset + (lst[i + 1]["t"] if i + 1 < len(lst) else end)
        h, body = CAP[c["key"]]
        out.append(f"Dialogue: 0,{ts(a)},{ts(b)},Cap,,{margin_l},50,0,,{{\\fs46\\b1\\c&HFFFFFF&}}{h}\\N{{\\fs10}} \\N{{\\fs29\\b0\\c&HF5E6DD&}}{body}")
    return out

head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,4,600,50,0,1
Style: Top,Inter,20,&H00DCCB7F,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,1,0,1,0,0,7,600,40,40,1
Style: Foot,Inter,18,&H00C8B4A0,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,1,600,40,36,1
Style: End,Inter,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,120,120,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
ev += events(cues["app"], 0.0, DA, 600)
ev += events(cues["streamlit"], DA, DB, 850)
T = DA + DB + DC
ev.append(f"Dialogue: 0,{ts(0)},{ts(DA)},Top,,600,40,40,,GOLDEN HOUR ASSISTANT · WEB APP (python3 server.py)")
ev.append(f"Dialogue: 0,{ts(DA)},{ts(DA + DB)},Top,,850,40,40,,STREAMLIT APP (streamlit run app.py)")
ev.append(f"Dialogue: 0,{ts(0)},{ts(DA)},Foot,,600,40,36,,Synthetic demo data only · Demo clock: 6 Jan 2027 · In an emergency call 1930")
ev.append(f"Dialogue: 0,{ts(DA)},{ts(DA + DB)},Foot,,850,40,36,,Synthetic demo data only · no API key needed")
ev.append(f"Dialogue: 0,{ts(DA + DB)},{ts(T)},End,,120,120,0,,{{\\fs56\\b1}}Golden Hour Assistant\\N{{\\fs14}} \\N{{\\fs30\\b0\\c&HF5E6DD&}}Web app: python3 server.py → localhost:8000    ·    Streamlit: streamlit run app.py\\N{{\\fs14}} \\N{{\\fs26\\c&HDCCB7F&}}It prepares; you report. In an emergency call 1930 or go to cybercrime.gov.in.\\N{{\\fs12}} \\N{{\\fs22\\c&HC8B4A0&}}github.com/NisuTanmay1234/ISP-project · synthetic cases only")
(D / "captions.ass").write_text(head + "\n".join(ev) + "\n", encoding="utf-8")

BG = "0x0b1a3a"
fc = (
    f"color=c={BG}:s=1280x720:r=25:d={DA:.3f}[bga];"
    f"[0:v]fps=25,setpts=PTS-STARTPTS[va];[bga][va]overlay=x=140:y=0:shortest=1[A];"
    f"color=c={BG}:s=1280x720:r=25:d={DB:.3f}[bgb];"
    f"[1:v]fps=25,setpts=PTS-STARTPTS[vb];[bgb][vb]overlay=x=50:y=0:shortest=1[B];"
    f"color=c={BG}:s=1280x720:r=25:d={DC:.3f}[C];"
    f"[A][B][C]concat=n=3:v=1:a=0[cat];[cat]subtitles={D / 'captions.ass'}:fontsdir=/usr/share/fonts/opentype/inter[out]"
)
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(D / "app.webm"), "-i", str(D / "streamlit.webm"), "-filter_complex", fc,
       "-map", "[out]", "-c:v", "libx264", "-preset", "slow", "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", OUT]
subprocess.check_call(cmd)
print(f"app {DA:.1f}s + streamlit {DB:.1f}s + end {DC:.1f}s = {T:.1f}s → {OUT}")

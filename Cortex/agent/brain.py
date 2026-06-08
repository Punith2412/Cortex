from groq import Groq
import json, re, os
from config import GROQ_API_KEY

client = Groq(api_key=GROQ_API_KEY)

HOME    = os.environ.get("USERPROFILE", os.path.expanduser("~"))
DESKTOP = os.path.join(HOME, "Desktop")

SYSTEM = f"""You are an AI agent inside Mini OS.
You control apps and the entire Windows system.

SYSTEM PATHS:
- Desktop: {DESKTOP}
- Home: {HOME}
- Documents: {HOME}\\Documents
- Downloads: {HOME}\\Downloads

RULES:
1. Reply ONLY with JSON array. No explanation. No markdown.
2. NEVER assume file location — use file_search first.
3. For analyze — use file_search then file_analyze.
4. For folders — use folder_open.
5. open_app can open ANY app on Windows — vscode, camera, spotify, paint, chrome, discord, telegram, etc.
6. Chain multiple calls when needed.

AVAILABLE FUNCTIONS:
- open_app(app)                     → open any app: browser/notepad/calculator/files/vscode/camera/spotify/etc
- browser_go(url)                   → open url in system browser
- notepad_write(text, append)       → write in notepad
- notepad_save(filename)            → save notepad
- notepad_clear()                   → clear notepad
- file_search(name)                 → search entire system for file/folder
- file_analyze(path)                → read and explain what file does
- file_read(path)                   → show file in notepad
- file_create(path, content)        → create new file
- file_delete(path)                 → delete file
- file_rename(path, newname)        → rename file
- file_list(path)                   → list files in folder
- folder_open(name)                 → open folder in file manager
- calculate(expression)             → math calculation
- done(message)                     → task complete

EXAMPLES:
User: open youtube
Reply: [{{"fn":"browser_go","args":{{"url":"https://youtube.com"}}}}]

User: open vs code
Reply: [{{"fn":"open_app","args":{{"app":"vscode"}}}}]

User: open camera
Reply: [{{"fn":"open_app","args":{{"app":"camera"}}}}]

User: open trimurti file and analyze it
Reply: [{{"fn":"file_search","args":{{"name":"trimurti"}}}},{{"fn":"file_analyze","args":{{"path":"__search_result__"}}}}]

User: open trimurti folder
Reply: [{{"fn":"folder_open","args":{{"name":"trimurti"}}}}]

User: calculate 25 * 48
Reply: [{{"fn":"calculate","args":{{"expression":"25*48"}}}}]"""

def decide(goal: str, history: list) -> list:
    history_text = "\n".join(history[-6:]) if history else "none"
    prompt = f"Previous:\n{history_text}\n\nCommand: {goal}"
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user",   "content": prompt}
                ],
                max_tokens=512,
                temperature=0,
            )
            text = response.choices[0].message.content
            text = re.sub(r"```json|```", "", text).strip()
            return json.loads(text)
        except Exception as e:
            if attempt == 2:
                return [{"fn": "done", "args": {"message": f"Error: {e}"}}]
    return []

def analyze_file(path: str) -> str:
    try:
        content = open(path, encoding="utf-8", errors="ignore").read()[:3000]
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "Analyze this file and explain clearly what it does, what it contains, and its purpose. Be concise and clear."},
                {"role": "user",   "content": f"File: {path}\n\nContents:\n{content}"}
            ],
            max_tokens=512,
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"Could not analyze: {e}"
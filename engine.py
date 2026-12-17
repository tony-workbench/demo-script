import csv
import hashlib
import io
import json
import math
import re

from model import generate


def features(text):
    result = {}
    blocked = 0
    text = re.sub(
        r"<!--.*?(?:-->|\Z)", lambda m: "\n" * m[0].count("\n"), text, flags=re.DOTALL
    )
    code = False
    for n, line in enumerate(text.splitlines(), 1):
        v = line.strip()
        if v.startswith(("```", "~~~")):
            code = not code
            continue
        if code:
            continue
        if v.startswith(">"):
            continue
        if heading := re.match(r"^(#{1,6})(?:\s|$)", v):
            v = re.sub(r"!\[[^]]*\]\([^)]*\)", "", v)
            v = re.sub(r"\[([^]]*)\]\([^)]*\)", r"\1", v)
            level = len(heading[1])
            if blocked and level > blocked:
                continue
            blocked = (
                level
                if (
                    re.search(
                        "community|license|contributing|acknowledg|sponsor|changelog|credits|support us|code of conduct|roadmap|future|planned|deprecated|limitations|todo|coming soon|计划|规划|路线|未来|限制",
                        v,
                        re.IGNORECASE,
                    )
                )
                else 0
            )
            continue
        v = re.sub(r"^[-*+]\s+", "", v).replace("**", "").strip()
        if re.search(
            r"^(?:visit |looking for |for questions|check out|for full |go to |our default|alt=|width=|height=|src=|meeting|commercial support|all the links|documentation |also see|you are welcome)|^\[[^\]]+\](?:\([^)]*\)|\[[^\]]*\])[., ]*$|^(?:\d+\. )?\[[^\]]+\]\(",
            v,
            re.IGNORECASE,
        ):
            continue
        v = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", v)
        if not re.search(r"[a-zA-Z\u3400-\u9fff]", v) or re.search(
            r"copyright|licen[cs]e|sponsor|contribut|thank you|stickers|funding|job board|support the project|join our|follow us|^visit |^please |^see |^!|^<|^\||changelog|discord|slack|^\[|^&|^:{2}|badge|^for more|^learn more|^#",
            v,
            re.IGNORECASE,
        ):
            continue
        if (
            blocked
            or not v
            or re.search(
                r"\b(?:no|not|never|cannot|planned|soon|unsupported|deprecated|todo|will|would|could)\b|n't|不支持|即将|计划|尚未|暂不|^<|^!|\[!|https?://",
                v,
                re.IGNORECASE,
            )
        ):
            continue
        v = re.sub(r"^[-*+]\s+", "", v).replace("**", "").strip()
        if len(v) > 220:
            v = re.split(r"(?<=[.!?。])\s+", v)[0]
        if 6 <= len(v) <= 350 and not v.endswith(":"):
            result[n] = v
    return result


def arrange(sec, weights, minimum):
    if not 120 <= sec <= 180:
        raise ValueError("Select 120–180 seconds")
    if sum(minimum) > sec:
        raise ValueError(f"Over by {sum(minimum) - sec} s. Remove or shorten a shot.")
    spare = sec - sum(minimum)
    lengths = [m + spare * w // sum(weights) for m, w in zip(minimum, weights)]
    for i in range(sec - sum(lengths)):
        lengths[i % len(weights)] += 1
    return lengths


def stamp(s):
    return f"{s // 60:02}:{s % 60:02}"


def run(d):
    text = d["readme"]
    available = features(text)
    target = int(d["seconds"])
    if not available:
        raise ValueError(
            "No short current feature lines. Add verified lines to the README."
        )
    rate = int(d["rate"])
    if not 60 <= rate <= 300:
        raise ValueError("Check words per minute")
    plan = d.get("plan", "").strip()
    if plan:
        ids = []
        times = []
        actions = []
        for line in plan.splitlines():
            parts = line.split("|", 2)
            ids.append(int(parts[0].strip().lstrip("L")))
            times.append(int(parts[1]) if len(parts) > 1 else 0)
            actions.append(parts[2].strip() if len(parts) > 2 else "")
    elif d.get("mode") == "Gemini":
        ids = generate(
            "Select up to 6 feature line numbers in demonstration order for the audience. Only return an array of integers.",
            [d["audience"], available],
        )
        if (
            not isinstance(ids, list)
            or not 1 <= len(ids) <= 8
            or not all(type(n) == int for n in ids)
        ):
            raise ValueError("Invalid scene selection. Choose lines manually.")
        times = [0] * len(ids)
        actions = [""] * len(ids)
    else:
        ids = list(available)[:6]
        times = [0] * len(ids)
        actions = [""] * len(ids)
    if not ids:
        raise ValueError("Select at least one feature")
    if any(i not in available for i in ids):
        raise ValueError("Unknown, outdated or excluded source line. Check the README.")
    if len(set(ids)) != len(ids) or any(x < 0 for x in times):
        raise ValueError("Duplicate line or negative duration")
    script = [available[i] for i in ids]
    login = next(
        (
            j
            for j, v in enumerate(script)
            if re.search(r"^(?:log in|sign in|登录)", v, re.IGNORECASE)
        ),
        None,
    )
    if any(
        re.search("download|下载", v, re.IGNORECASE)
        and (
            login is not None
            and login > j
            or login is None
            and re.search("requires login|登录后", v, re.IGNORECASE)
        )
        for j, v in enumerate(script)
    ):
        raise ValueError("Show sign-in before download")
    weights = [15, 30, 40, 45, 20] if len(ids) == 5 else [1] * len(ids)
    required = [
        max(
            1,
            math.ceil(len(re.findall(r"[a-zA-Z0-9]+|[\u3400-\u9fff]", v)) * 60 / rate),
            t,
        )
        for v, t in zip(script, times)
    ]
    durations = (
        arrange(target, weights, required)
        if not all(t >= r for t, r in zip(times, required)) or sum(times) != target
        else times
    )
    rows = []
    cards = []
    start = 0
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Start", "End", "Line", "Narration", "Action"])
    for i, t, v, act in zip(ids, durations, script, actions):
        if not act:
            focus = (
                "input and resulting state"
                if d["audience"] == "Developers"
                else "result"
            )
            act = f"Frame the {focus}. "
            if re.search(r"import|upload|add|导入", v, re.IGNORECASE):
                act += "Show the source, complete the step and hold on the new item."
            elif re.search(r"export|save|download|导出", v, re.IGNORECASE):
                act += "Track the pointer and open the saved output for comparison."
            elif re.search(r"review|preview|check|查看", v, re.IGNORECASE):
                act += "Zoom in on the key value and pause for the viewer."
            else:
                act += "Capture the state before and after. Hold for two seconds."
        end = start + t
        label = f"{stamp(start)} – {stamp(end)}  ·  L{i}"
        cards.append([label, v + "\n↳ " + act])
        rows.append({"line": i, "start": start, "end": end, "speech": v, "action": act})
        w.writerow(
            [
                stamp(start),
                stamp(end),
                i,
                *[
                    ("'" + x if x.lstrip().startswith(("=", "+", "-", "@")) else x)
                    for x in (v, act)
                ],
            ]
        )
        start = end
    version = hashlib.sha256(text.encode()).hexdigest()[:10]
    return {
        "title": f"{len(rows)} shots · {stamp(start)}",
        "summary": f"Estimated · README {version} · review lines before recording",
        "cards": cards,
        "files": {
            "shots.csv": buf.getvalue(),
            "timeline.json": json.dumps(rows, ensure_ascii=False, indent=2),
            "prompter.txt": "\n\n".join(script),
        },
        "timeline": rows,
    }

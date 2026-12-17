import itertools
import json

from engine import features, run


def example(i):
    action = ["Open the workspace", "Run the command", "Start the local server"][
        i // 20
    ]
    return f"# Version {i}\n- {action}\n- Import {i + 2} files\n- Cannot sync\n- Review the preview\n- Export CSV\n- Check the receipt\n## Roadmap\n- Share to cloud"


def main():
    errors = 0
    for i in range(60):
        for target in [120, 180]:
            d = run(
                {
                    "readme": example(i),
                    "seconds": target,
                    "rate": 130,
                    "audience": "Developers",
                }
            )
            rows = d["timeline"]
            assert [r["line"] for r in rows] == [2, 3, 5, 6, 7]
            assert (
                rows[0]["start"] == 0
                and rows[-1]["end"] == target
                and all(a["end"] == b["start"] for a, b in itertools.pairwise(rows))
            )
            errors += int(any("cloud" in r["speech"] for r in rows))
    data = {
        "readme": example(0),
        "seconds": 150,
        "rate": 130,
        "audience": "Everyone",
        "plan": "2|15\n3|30\n5|40\n6|45\n7|20",
    }
    r = run(data)
    assert [i["end"] for i in r["timeline"]] == [
        15,
        45,
        85,
        130,
        150,
    ] and "Estimated" in r["summary"]
    for case in [
        {"plan": "2|181", "seconds": 180},
        {"readme": "- Download\n- Log in", "plan": "1\n2"},
        {"readme": "- Does not support export", "plan": "1"},
        {"plan": "9"},
    ]:
        try:
            run({**data, **case})
        except ValueError:
            pass
        else:
            raise AssertionError(case)
    import pathlib

    times = json.loads((pathlib.Path(__file__).parent / "readings.json").read_text())
    for i, read in enumerate(times):
        for target in (120, 180):
            scene = run(
                {
                    "readme": example(i),
                    "seconds": target,
                    "rate": 130,
                    "audience": "Everyone",
                }
            )
            assert all(
                duration <= shot["end"] - shot["start"]
                for duration, shot in zip(read, scene["timeline"])
            )
    assert not features("---\n## License\nMIT license\n## Roadmap\n- Export CSV")
    print(
        json.dumps(
            {
                "measured_voice_clips": 300,
                "tasks": 120,
                "overflow": 0,
                "roadmap_leaks": errors,
                "documents": 60,
            }
        )
    )


if __name__ == "__main__":
    main()

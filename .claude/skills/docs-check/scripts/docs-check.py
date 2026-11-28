#!/usr/bin/env python3
"""문서의 검사. 글로 쓴 규칙을 실행할 수 있는 검사로 바꾼 것이다.

  keywords  문서의 RFC 2119 키워드가 규칙대로 쓰였는가

끝의 코드: 0은 통과, 1은 실패, 2는 검사할 수 없음(미확정).
표준 라이브러리만 쓴다.
"""
import argparse
import re
import sys
from pathlib import Path

PASS, FAIL, INCONCLUSIVE = 0, 1, 2


def read(path):
    return Path(path).read_text(encoding="utf-8")


def report(name, problems, summary):
    if problems:
        print(f"실패: {name}")
        for p in problems:
            print(f"  - {p}")
        print(f"  ({summary})")
        return FAIL
    print(f"통과: {name} ({summary})")
    return PASS


def inconclusive(name, why):
    print(f"미확정: {name}. {why}")
    return INCONCLUSIVE


# ------------------------------------------------------------- keywords

BOLD = re.compile(r"\*\*[^*]+\*\*")
LEVEL_ROW = re.compile(r"^\|\s*([A-Za-z0-9.\-]+)\s*\|\s*(MUST NOT|MUST|SHOULD|MAY)\s*\|(.*)$")
LEVEL_WORD = {"MUST": "반드시", "MUST NOT": "절대", "SHOULD": "권장한다", "MAY": "수 있다"}
CODE = re.compile(r"`[^`]*`")
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”")


def requirement_lines(text):
    """요구가 있을 수 있는 줄만 준다. 읽는 법, 상태의 줄, 코드 블록은 뺀다."""
    skip_section = in_code = False
    for no, line in enumerate(text.splitlines(), 1):
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if line.startswith("#"):
            skip_section = "읽는 법" in line
            continue
        if skip_section or re.match(r"^- (상태|읽는 법)\s*:", line):
            continue
        yield no, line


def cmd_keywords(args):
    files = [Path(f) for f in args.files]
    problems, counts = [], {"반드시": 0, "절대": 0, "권장한다": 0, "MAY": 0}
    for f in files:
        for no, line in requirement_lines(read(f)):
            where = f"{f}:{no}"
            bolds = " ".join(BOLD.findall(line))
            plain = QUOTED.sub("", CODE.sub("", BOLD.sub("", line)))
            counts["반드시"] += bolds.count("반드시")
            counts["절대"] += bolds.count("절대")
            counts["권장한다"] += bolds.count("권장한다")
            counts["MAY"] += bolds.count("수 있다")
            for word in ("반드시", "절대"):
                if word in plain:
                    problems.append(f"{where} 굵지 않은 \"{word}\". 요구면 굵게 쓰고, 설명이면 다른 말을 쓴다")
            if re.search(r"수\s*(있|없)", plain):
                problems.append(f"{where} 허용(MAY)이 아닌 \"수 있다/없다\". 능력과 가능성에는 다른 말을 쓴다")
            m = LEVEL_ROW.match(line)
            if m:
                id_, level, rest = m.groups()
                rest_bold = " ".join(BOLD.findall(rest))
                if LEVEL_WORD[level] not in rest_bold:
                    problems.append(f"{where} {id_}의 수준은 {level}인데 문장에 굵은 \"{LEVEL_WORD[level]}\"가 없다")
                if level == "MUST" and "절대" in rest_bold and "반드시" not in rest_bold:
                    problems.append(f"{where} {id_}의 수준은 MUST인데 문장은 금지다")
    summary = f"문서 {len(files)}개, " + ", ".join(f"{k} {v}" for k, v in counts.items())
    return report("keywords", problems, summary)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keywords")
    k.add_argument("files", nargs="+")
    k.set_defaults(fn=cmd_keywords)
    args = p.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()

"""Fastest run-length encoder.

Input contract (from the kit examples): each input file holds one line of
text, e.g. ``aaabbc``.  The output is the run-length encoding of that line:
every maximal run of equal characters becomes the character followed by its
decimal count, e.g. ``a3b2c1``.  ``abcd`` -> ``a1b1c1d1`` and ten ``z``
characters -> ``z10``.

The grader (program/v1) runs this file with python3.13, reading cases from
$MAKEFUN_INPUT_DIR (default /input) as ``<id>.in`` and expecting
``<id>.out`` in $MAKEFUN_OUTPUT_DIR (default /output).  For local use it also
accepts ``main.py IN OUT`` file arguments, or stdin -> stdout when no input
directory exists.

Speed strategy for large ASCII inputs: sample three small windows to learn
the run-length distribution, then pick the cheapest of three C-heavy
encoders for that distribution:

* mostly singles -- a possessive-backreference regex finds only the runs of
  length >= 2, while the stretches between them (all single characters) are
  expanded to ``c1c1...`` by bytearray slice assignment;
* many doubles -- interleave the whole input with ``1`` the same way, then
  one regex substitution collapses each repeated ``c1c1...`` block to
  ``c<count>`` (only used when the byte ``1`` itself is absent, so the
  interleaved form is unambiguous);
* uniform short runs -- ``itertools.groupby`` over the bytes.

Python-level work is then proportional to the number of repeated runs, not
to the input length.  Small inputs use a plain loop so the ``re`` import
cost is never paid for them.  Non-ASCII input is decoded as UTF-8 and
encoded per character.
"""

import os
import sys

# Tokens for short runs of every byte value: _TOK[b][c] == bytes([b]) + str(c).
# Only counts 2..9 are precomputed (2560 small objects); longer runs are
# formatted on demand, which is rare relative to the input size.
_TOK = [[bytes([b]) + str(c).encode() for c in range(10)] for b in range(256)]

_LONG = None  # compiled regexes / tables, built lazily on first large input
_RUN_UNIT = None
_UNIT_TOKENS = None


def _encode_small(data):
    """Plain per-byte loop; best for small inputs (no imports needed)."""
    if not data:
        return b""
    out = []
    append = out.append
    prev = data[0]
    count = 1
    for byte in data[1:]:
        if byte == prev:
            count += 1
        else:
            append(_TOK[prev][count] if count < 10
                   else bytes([prev]) + str(count).encode())
            prev = byte
            count = 1
    append(_TOK[prev][count] if count < 10
           else bytes([prev]) + str(count).encode())
    return b"".join(out)


def _encode_segmented(data):
    """Segmented encoder: regex finds runs >= 2, slice assignment does singles."""
    global _LONG
    if _LONG is None:
        import re
        _LONG = re.compile(rb"(.)\1++", re.S)
    parts = []
    append = parts.append
    pos = 0
    for match in _LONG.finditer(data):
        start, end = match.span()
        if start > pos:
            seg = data[pos:start]
            buf = bytearray(2 * len(seg))
            buf[0::2] = seg
            buf[1::2] = b"1" * len(seg)
            append(buf)
        count = end - start
        byte = data[start]
        append(_TOK[byte][count] if count < 10
               else bytes([byte]) + str(count).encode())
        pos = end
    if pos < len(data):
        seg = data[pos:]
        buf = bytearray(2 * len(seg))
        buf[0::2] = seg
        buf[1::2] = b"1" * len(seg)
        append(buf)
    return b"".join(parts)


def _encode_interleaved(data):
    """Interleave with '1', then collapse repeated units in one regex pass.

    Caller must guarantee b"1" not in data: then every unit is ``char + '1'``
    with char != '1', so a repeated unit can only be a genuine run.
    """
    global _RUN_UNIT, _UNIT_TOKENS
    if _RUN_UNIT is None:
        import re
        _RUN_UNIT = re.compile(rb"((.)1)\1++", re.S)
        _UNIT_TOKENS = {}
        for byte in range(256):
            unit = bytes([byte]) + b"1"
            for count in range(2, 21):
                _UNIT_TOKENS[unit * count] = bytes([byte]) + str(count).encode()
    buf = bytearray(2 * len(data))
    buf[0::2] = data
    buf[1::2] = b"1" * len(data)
    tokens = _UNIT_TOKENS

    def repl(match):
        group = match.group()
        try:
            return tokens[group]  # run length 2..20: precomputed token
        except KeyError:
            return group[:1] + str(len(group) // 2).encode()

    return _RUN_UNIT.sub(repl, bytes(buf))


def _encode_groupby(data):
    """groupby encoder: best when almost every run has the same short length."""
    from itertools import groupby

    out = []
    append = out.append
    for byte, group in groupby(data):
        count = len(list(group))
        append(_TOK[byte][count] if count < 10
               else bytes([byte]) + str(count).encode())
    return b"".join(out)


def _encode_large(data):
    """Pick an encoder from the run-length distribution of sampled windows."""
    n = len(data)
    window = 2048
    mid = n // 2
    sample = data[:window] + data[mid:mid + window] + data[n - window:]
    runs = 0
    singles = 0
    prev = -1
    run_len = 0
    for byte in sample:
        if byte == prev:
            run_len += 1
        else:
            if run_len == 1:
                singles += 1
            runs += 1
            prev = byte
            run_len = 1
    if run_len == 1:
        singles += 1
    long_runs = runs - singles
    avg_run = len(sample) / runs
    if singles * 7 < runs and avg_run <= 8:
        # Almost no singles and short runs: groupby beats both regex paths.
        return _encode_groupby(data)
    if long_runs * 50 > len(sample) and b"1" not in data:
        # Repeated runs are dense: one interleaved substitution pass wins.
        return _encode_interleaved(data)
    return _encode_segmented(data)


def _encode_text(text):
    """Encode a str per character (non-ASCII path)."""
    if not text:
        return ""
    out = []
    append = out.append
    prev = text[0]
    count = 1
    for char in text[1:]:
        if char == prev:
            count += 1
        else:
            append(prev + str(count))
            prev = char
            count = 1
    append(prev + str(count))
    return "".join(out)


def encode_line(data):
    """Encode one input line (bytes, without the trailing newline)."""
    if data.isascii():
        if len(data) < 32768:
            return _encode_small(data)
        return _encode_large(data)
    return _encode_text(data.decode("utf-8")).encode("utf-8")


def encode(data):
    """Encode a whole input file: strip the final newline, encode per line."""
    if data.endswith(b"\n"):
        data = data[:-1]
        if data.endswith(b"\r"):
            data = data[:-1]
    if b"\n" in data:
        lines = data.split(b"\n")
        return b"\n".join(
            encode_line(line[:-1] if line.endswith(b"\r") else line)
            for line in lines
        ) + b"\n"
    return encode_line(data) + b"\n"


def main(argv):
    if len(argv) >= 3:
        with open(argv[1], "rb") as handle:
            data = handle.read()
        with open(argv[2], "wb") as handle:
            handle.write(encode(data))
        return 0

    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    if os.path.isdir(input_dir):
        os.makedirs(output_dir, exist_ok=True)
        for name in sorted(os.listdir(input_dir)):
            if not name.endswith(".in"):
                continue
            with open(os.path.join(input_dir, name), "rb") as handle:
                data = handle.read()
            out_path = os.path.join(output_dir, name[:-3] + ".out")
            with open(out_path, "wb") as handle:
                handle.write(encode(data))
            os.chmod(out_path, 0o644)
        return 0

    data = sys.stdin.buffer.read()
    sys.stdout.buffer.write(encode(data))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

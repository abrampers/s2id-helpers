# s2level — Read S2 Cell IDs and print their S2 levels

A tiny CLI that reads a JSON file of S2 Cell IDs and outputs each cell’s **S2 level** in **JSON** or **CSV**.

The script determines level directly from the 64-bit `CellID` bit layout (no external S2 library needed).

---

## Requirements

* Python **3.8+**
* No third-party packages (uses only the standard library)

---

## Install / Setup

1. Save the script as `s2level.py` (make it executable if you like):

   ```bash
   chmod +x s2level.py
   ```

2. (Optional) Put it on your `PATH` or call with `python3 s2level.py`.

---

## Input format

The input file must be **JSON** and provide the S2 IDs either as:

* A plain array:

  ```json
  [4799241161006206976, "0x428f6d54c", "5201531801246609408"]
  ```

* Or wrapped in one of these keys:

  ```json
  { "cells": [ "0x428f6d54c", 4799241161006206976 ] }
  ```

  (also accepted: `{ "ids": [...] }` or `{ "data": [...] }`)

IDs can be:

* integers: `4799241161006206976`
* strings (decimal): `"5201531801246609408"`
* strings (hex with `0x`): `"0x428f6d54c"`

---

## Usage

```bash
./s2level.py <filename> [-f json|csv]
# or
python3 s2level.py <filename> --format json
```

**Arguments:**

* `filename` (required): path to the JSON file (see “Input format”).
* `-f, --format` (optional): `json` (default) or `csv`.

---

## Examples

### 1) JSON output (default)

**example.json**

```json
[4799241161006206976, "0x428f6d54c", "5201531801246609408"]
```

Run:

```bash
./s2level.py example.json
```

Output:

```json
[
  { "id": "4799241161006206976", "level": 15 },
  { "id": "0x428f6d54c", "level": 10 },
  { "id": "5201531801246609408", "level": 12 }
]
```

### 2) CSV output

```bash
./s2level.py example.json --format csv
```

Output:

```
id,level,error
4799241161006206976,15,
0x428f6d54c,10,
5201531801246609408,12,
```

### 3) Wrapped object input

**wrapped.json**

```json
{ "cells": ["0x428f6d54c", 4799241161006206976] }
```

```bash
./s2level.py wrapped.json -f json
```

---

## Output schema

* **JSON**: array of objects

  ```json
  { "id": "<original ID as string>", "level": <int|null>, "error": "<string optional>" }
  ```
* **CSV**: header row + rows with `id,level,error`
  (empty `level` if invalid)

---

## Validation & errors

For each item:

* If the value can’t be parsed as a non-negative `uint64`, you get
  `{"error": "…", "level": null}` (or an empty `level` in CSV).
* If parsed but **not a valid S2 CellID** (e.g., bad face bits or trailing-1 not on an even index), you get
  `error: "invalid S2 CellID"`.

**Process-level errors** (terminate with a non-zero exit code):

* Missing or unreadable file
* Invalid JSON structure
* No array found at top level or under `cells`/`ids`/`data`

---

## How it works (short version)

The script inspects the CellID’s **least significant 1 bit** (the “trailing 1”).
For a level **k** cell, that bit is at position `2*(MAX_LEVEL - k)`; therefore
`k = MAX_LEVEL - (shift // 2)` where `shift` is the bit index of the trailing 1.
It also checks the **face** (top 3 bits) is 0–5 and that `shift` is **even**.

(There’s an ASCII diagram and doc links inside the script if you’re curious.)

---

## Tips

* Works fine on large files; if you process millions of IDs, redirect output to a file:

  ```bash
  ./s2level.py big.json -f csv > levels.csv
  ```
* Hex strings must start with `0x` (e.g., `"0x1234"`).
* If your producer sometimes writes floats, the script accepts float values that are exactly integers.

---

## License

Use freely. Attribution appreciated if you share it around.


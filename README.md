# json-merge

Deep-merge two JSON documents. Values from the second document win.

Standard library only. Python 3.9+.

## How it works

When both values are objects, keys are merged recursively. A key only in the overlay is added. A key only in the base is kept.

When the values are not both objects, the overlay replaces the base. That includes a type change, and a `null` in the overlay.

Arrays are replaced by default. `--arrays concat` joins two arrays instead, including when the documents themselves are arrays. If only one side is an array, the overlay still replaces the base.

Object keys in the output are sorted.

## Usage

```bash
python3 json_merge.py samples/base.json samples/overlay.json
python3 json_merge.py --arrays concat samples/base.json samples/overlay.json
```

| Option | Meaning |
| --- | --- |
| `--arrays replace` | Overlay arrays replace base arrays. Default. |
| `--arrays concat` | Concatenate arrays when both sides are arrays. |
| `--indent N` | Output indent. Default 2. Use 0 for compact JSON. |

## Output

Stdout is the merged JSON.

Stderr is one JSON summary: `arrays`, `base_type`, `overlay_type`, `result_type`, and `status`.

Exit codes: `0` ok, `2` missing file, invalid JSON, or bad option.

## Sample

`samples/base.json` and `samples/overlay.json` are fictional pipeline configs.

```text
$ python3 json_merge.py samples/base.json samples/overlay.json
{
  "pipeline": "orders_daily",
  "retries": 4,
  "schedule": "0 2 * * *",
  "sources": [
    "payments"
  ],
  "tags": {
    "env": "dev"
  },
  "target": {
    "format": "parquet",
    "schema": "curated",
    "table": "orders_v2"
  }
}
```

Stderr:

```json
{"arrays": "replace", "base_type": "dict", "overlay_type": "dict", "result_type": "dict", "status": "ok"}
```

With `--arrays concat`, `sources` becomes `["orders", "customers", "payments"]`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Limits

This is not JSON Merge Patch: a `null` overlay replaces the value instead of deleting the key. Arrays are not merged by item identity. The input files are not modified.

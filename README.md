# csvslice-cli

A small stdlib-only utility for inspecting CSV exports of SSH host inventories. It treats each row as a record, filters on exact string equality, and projects the requested columns in the order given.

## Behavior

- `--where COLUMN=VALUE` may be repeated; all predicates must match.
- Predicates compare the raw CSV cell text, so `port=22` matches `22` and not `022`.
- An empty value (`status=`) matches only an empty cell.
- `--columns id,name,status` controls output order; duplicate names are preserved.
- Without `--columns`, the original header order is retained.
- Header names are case-sensitive and must exist before filtering begins.
- Empty predicates, empty column names, and unknown columns exit with status `2`.
- `--output FILE` writes the sliced CSV to a file; otherwise rows go to stdout.

## Usage

Given `ssh_hosts.csv`:

```csv
id,name,status,host,port
1,web-01,active,10.0.0.5,22
2,bastion,active,10.0.0.7,2222
3,legacy,retired,10.0.0.9,22
```

```sh
python csvslice.py ssh_hosts.csv --where status=active --columns id,name,port
```

Output:

```csv
id,name,port
1,web-01,22
2,bastion,2222
```

## Caveats

The filter language is intentionally limited to equality. Quoting, numeric comparison, regexes, and multiline CSV cells are outside the current scope. The input is read with UTF-8 and output uses LF line endings.

## Tests

```sh
python -m unittest discover -s tests -v
```

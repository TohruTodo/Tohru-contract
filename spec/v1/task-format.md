# Tohru task format contract, version 1

## 1. Scope

This document defines the on-disk task repository used by Tohru clients, the read
model produced from it, and the write behavior that keeps clients compatible.

Terms `MUST`, `MUST NOT`, `SHOULD`, and `MAY` are normative.

Reference data:

- Unicode 16.0.0 for character properties, normalization, case conversion, and
  code point order.
- CommonMark for Markdown links, with the GitHub Flavored Markdown (GFM)
  extensions used by Tohru.
- RFC 8259 for JSON files.

A client conforms to this contract by implementing the behavior in this
document and passing every fixture under `fixtures/v1`.

## 2. Text primitives

### 2.1 Encoding and lines

- Files are UTF-8. A file that starts with a byte order mark is invalid.
- Readers accept LF (`U+000A`), CRLF (`U+000D U+000A`), and CR (`U+000D`) line
  endings.
- Readers normalize line endings to LF. Writers emit LF only.
- Behavior for invalid UTF-8, unreadable files, and symbolic links is undefined.

### 2.2 White space

`White_Space` means the Unicode property of the same name. The set is:

```text
U+0009..U+000D, U+0020, U+0085, U+00A0, U+1680,
U+2000..U+200A, U+2028, U+2029, U+202F, U+205F, U+3000
```

- `trim(text)` removes `White_Space` code points from both ends.
- `collapse(text)` replaces each run of `White_Space` code points with one
  space (`U+0020`) and then applies `trim`.

### 2.3 Normalization and case

- Path segments, group names, topic names, and slugs are normalized to Unicode
  NFC.
- A task title and body are stored as read. They are not normalized.
- Default lowercase follows Unicode Section 3.13, with no locale tailoring:
  - Map each code point with the simple lowercase mapping from `UnicodeData.txt`.
  - Map `U+0130` to `U+0069 U+0307`.
  - Map `U+03A3` to `U+03C2` when `Final_Sigma` holds, otherwise `U+03C3`.
- `Final_Sigma` holds at a code point `c` when `c` is cased, the nearest
  preceding non-`Case_Ignorable` code point is cased, and the nearest following
  non-`Case_Ignorable` code point is absent or not cased.
- `Cased` and `Case_Ignorable` are the Unicode derived properties of the same
  names.

### 2.4 Code point order

Ordering by code point compares the sequence of Unicode scalar values
lexicographically. This is the order of UTF-8 bytes for valid UTF-8.

### 2.5 Letter, mark, number

`L/M/N` means the Unicode general categories Letter, Mark, and Number. It is
used by the title grammar and the slug.

## 3. Repository layout

A repository stores tasks under `tasks/`:

```text
tasks/
├── _config.json
├── _order.json
├── README.md
├── <id>_<slug>.md
├── <group>/
│   ├── README.md
│   ├── <id>_<slug>.md
│   └── <topic>/
│       └── <id>_<slug>.md
├── _done/
│   └── <group>/...
└── _archived/
    └── [_done/]<group>/...
```

- The first path segment is a state directory: `_done` or `_archived`.
- `_archived/_done/` means archived and done. `_done` is recognized only at the
  second segment under `_archived`.
- Remaining segments are the slug of the group, the slug of the topic, and the
  file name.
- State directories are reserved. A group cannot start with `_` because the
  title grammar requires a letter, mark, or number first.
- The folder carries the state. State is never stored in frontmatter.
- On-disk file and directory names MUST be NFC. A name in another normalization
  form is invalid.

## 4. Titles

### 4.1 Grammar

```text
LETTER  = code point with category L, M, or N
PREFIX  = LETTER+ ( [ _ - ]+ LETTER+ )*
TOPIC   = LETTER+ ( [ space _ - ]+ LETTER+ )*
TITLE   = PREFIX ( "(" TOPIC ")" )? ":" White_Space* BODY
```

`BODY` is the remaining text. It is non-empty after `trim`.

### 4.2 Parsing

Given a title and a set of inbox aliases:

1. Set `trimmed = trim(title)`.
2. If `trimmed` starts with one or two ASCII digits, then `:`, then exactly two
   ASCII digits, then `White_Space` or end, the title is untagged.
3. Match `TITLE` against the whole `trimmed` value. If no match, the title is
   untagged.
4. Compute `group` and `topic` with the rules in 4.3. Compute `text` with
   `trim`.
5. If `text` is empty, the title is untagged.
6. If `group` is one of `http`, `https`, `ftp`, `file`, `mailto`, `tel`, `data`,
   or `javascript`, or `text` starts with `//` or `\`, the title is untagged.
7. If `group` is an inbox alias, the title is untagged and `text` is the result
   of rule 4.
8. Otherwise the title is tagged with `group`, optional `topic`, and `text`.

An untagged title has no group, no topic, and `text` equal to `trimmed`, except
rule 7 where `text` is the body.

Examples:

| Title | Group | Topic | Text |
| --- | --- | --- | --- |
| `one` | none | none | `one` |
| `work: weekly` | `work` | none | `weekly` |
| `work(ui): weekly` | `work` | `ui` | `weekly` |
| `inbox: buy milk` | none | none | `buy milk` |
| `12:30 standup` | none | none | `12:30 standup` |
| `work:` | none | none | `work:` |

### 4.3 Group and topic text

`group`:

1. NFC.
2. Lowercase.
3. Replace `_` with a space.
4. `collapse`.

`topic`:

1. NFC.
2. Lowercase.
3. Remove every code point that is not `L/M/N`, `White_Space`, `_`, or `-`.
4. `collapse`.

Inbox aliases are normalized with `collapse`, lowercased, empty values dropped,
and deduplicated. The alias `inbox` is always present.

## 5. Slug and path

### 5.1 Slug

```text
slug(raw):
  text = lowercase(NFC(raw))
  out = ""
  for each code point cp in text:
    if cp is L/M/N: out += cp
    else if out does not end with "_": out += "_"
  out = trim_underscore(out)
  out = first 48 code points of out
  out = trim_underscore(out)
  if out is empty: out = "task"
  return out
```

`trim_underscore` removes leading and trailing `_` characters.

### 5.2 Path

For a task with state `(done, archived)`, parsed title `(group, topic, text)`,
stored title `title`, and id `id`, the canonical path relative to `tasks/` is:

```text
[ _archived/ [ _done/ ] ] [ slug(group)/ ] [ slug(topic)/ ] <id>_<slug(title)>.md
```

`slug(title)` uses the full stored title, not the parsed `text`.

### 5.3 Validity

A file is valid when its normalized relative path equals its canonical path.
Two exceptional cases are handled first:

- A file named exactly `README.md` is a folder note, not a task.
- Files are grouped by `id` before validation. See 6.2.

## 6. Task files

### 6.1 Frontmatter

A task file starts with a line containing exactly `---` and has a later line
containing exactly `---`.

Between the delimiters, each line is `key: value`:

- Split at the first `:`.
- `key` and `value` are `trim`ed.
- A line without `:` makes the file invalid.
- Duplicate keys keep the last value.
- Unknown keys are ignored.

Required keys:

| Key | Value |
| --- | --- |
| `id` | Non-empty text. |
| `title` | Text, possibly empty. |
| `created` | Signed 64-bit decimal integer. |
| `updated` | Signed 64-bit decimal integer. |

A missing key, an empty `id`, or an unparsable integer makes the file invalid.
An empty title is valid at file level and ignored by the read model.

The body is every line after the closing delimiter joined with `\n`. A trailing
line ending therefore produces a trailing `\n` in the body.

Example:

```markdown
---
id: 1732000000000-0001
title: work(reports): Weekly report
created: 1732000000000
updated: 1732000000000
---

Body text.
```

### 6.2 Read model

Scan every file under `tasks/` whose extension is exactly `.md`:

1. Read the file. A file named exactly `README.md` is a folder note. A
   non-blank body becomes a readme with its relative path under `tasks/`. A
   blank body is ignored.
2. Parse the frontmatter. A parse failure makes the file invalid.
3. Drop tasks with a blank title. They are not invalid.
4. Group remaining files by `id`. For each group, keep the file with the
   greatest `updated`; on a tie, keep the greatest relative path in code point
   order. Other files are duplicate copies and are not part of the model.
5. For the kept file, if the group has one copy, its relative path MUST equal
   its canonical path. If the group has several copies, the kept file is
   treated as if it were at its canonical path. A violation of this rule makes
   the file invalid.
6. A reader MUST NOT modify files. A client that also writes MAY repair
   duplicate copies and blank readmes.

The read model has:

- `tasks`: sorted by canonical `path` in code point order.
- `invalid`: relative paths of invalid files, sorted in code point order.
- `readmes`: sorted by relative `path` in code point order.
- `order`: parsed `_order.json`. See section 8.
- `config`: effective configuration. See section 7.

Paths in the model use `/` separators and are NFC.

## 7. Configuration

`tasks/_config.json` stores repository-wide settings:

```json
{
  "version": 1,
  "inboxPrefixes": ["inbox"],
  "notePrefixes": ["note"]
}
```

- `version` MUST be `1`. A missing file, invalid JSON, or a different version
  yields the default configuration.
- `inboxPrefixes` and `notePrefixes` are arrays of strings. Non-strings, empty
  values after normalization, and duplicates are dropped. A field that is not
  an array is treated as missing.
- Prefix normalization is NFC, lowercase, and `collapse`.
- `inboxPrefixes` always contains `inbox` in the effective configuration, even
  when the field is missing or omits it.
- A missing `notePrefixes` defaults to `["note"]`. An explicit empty array is
  kept.
- Effective arrays are sorted in code point order.
- Unknown fields are ignored.
- The file is committed with the repository and included in ZIP export.

Writers emit:

```text
{
  "version": 1,
  "inboxPrefixes": ["inbox"],
  "notePrefixes": ["note"]
}
```

with two-space indentation, compact arrays, keys in the order above, and one
trailing newline.

When the effective inbox aliases change, a writing client MUST recompute
canonical paths for every task, move files whose path changes, and rewrite task
links in the same change.

## 8. Order file

`tasks/_order.json` stores manual sibling order:

```json
{
  "groups": ["work"],
  "children": {"work": ["k:1732000000000-0001", "t:reports"]},
  "tasks": {"work|reports": ["1732000000000-0001"]}
}
```

- The file is parsed as standard JSON.
- A missing file, invalid JSON, or a non-object value yields the empty order.
- `groups` is an array of group display keys.
- `children` maps a group display key to node keys. A node key is `k:<taskId>`
  for a task or `t:<topic>` for a topic.
- `tasks` maps `<group>|<topic>` to task ids.
- Non-string array elements are dropped. A non-array value becomes an empty
  array. Unknown fields are dropped.
- Display keys use group and topic text from section 4.3.

Writers emit:

```text
{
  "groups": ["a", "b"],
  "children": {"a": ["k:1", "t:x"]},
  "tasks": {"a|x": ["1"]}
}
```

with two-space indentation, compact arrays and maps, entries in insertion
order, and one trailing newline. Strings are escaped as JSON strings.

## 9. Writing tasks

### 9.1 Identity and timestamps

- New ids use `<epochMillis>-<dddd>` where `dddd` is four ASCII digits.
- Readers accept any non-empty id.
- `created` and `updated` are Unix epoch milliseconds.
- A save sets `updated` to the save time.
- A write operation fixture may provide `now` as the save time used by the
  fixture runner.

### 9.2 Serialization

A task file is:

```text
---
id: <id>
title: <title>
created: <created>
updated: <updated>
---
<body>
```

- `title` is written on one line: CR and LF become a space, then `trim`.
- The four keys appear in the order above.
- `body` is written unchanged after the closing delimiter.
- No newline is added after the body.

### 9.3 Saves and moves

- The target path is the canonical path from section 5.2.
- If only the path changes and the file content is otherwise unchanged, the
  client MAY move the bytes without rewriting.
- If the path changes, the client MUST rebase the task's own task links and
  rewrite task links in referring tasks.
- A state change moves the file to the matching state directory.
- A blank title is not written as a new task.

### 9.4 Task links

A task link is a CommonMark link destination whose normalized value names a
task file:

1. `trim` the destination.
2. Remove one pair of surrounding `<` and `>`.
3. Split at the first `#`. The suffix, including `#`, is the fragment.
4. If the path contains `://` or starts with `mailto:`, it is not a task link.
5. URL-decode the path as UTF-8.
6. Take the substring after the last `/` and normalize it to NFC.
7. It is a task link when the result ends with `.md` and is not empty.

The task id is resolved by leaf file name.

When a target path changes:

- In the moved task, each task link destination is resolved through the current
  leaf-to-path map and rewritten relative to the moved task's new directory.
- In every referring task, each destination whose leaf equals the old leaf is
  rewritten relative to the referring task's path.
- The fragment is preserved.
- The replacement path is written without URL encoding. It is wrapped in
  `<` and `>` when it contains `White_Space`.
- If a link label is exactly `[<old title>]`, it becomes `[<new title>]` with
  `\`, `[`, and `]` escaped in the new label. Other labels are unchanged.
- Code spans, fenced code blocks, and HTML are not task links.

Images with a task link destination are treated as task links.

### 9.5 Other files

- A writer MAY delete a blank `README.md`.
- Settings and order writes are done in one change with the affected task
  files.

## 10. JSON read model

The JSON form of the read model is defined by
`schema/v1/repository.schema.json`. Consumers that expose JSON MUST use this
shape.

## 11. Versioning

- `VERSION` contains the contract major version.
- Specs, schemas, and fixtures live under a major-version directory (`v1`).
- A change to existing fixtures, canonical paths, parsing, or the read model is
  a major change.
- New fixtures for already specified behavior and new optional read-model
  fields are a minor change.
- Releases use annotated tags `v<major>.<minor>.<patch>`.
- A consumer MUST declare the major version it implements and MUST run the
  fixtures pinned by its dependency.

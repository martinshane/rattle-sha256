# Mutation tests

Each row records a deliberate change and the declaration or proof goal
that rejected it. The changes were applied one at a time and reverted.
Rows 1–16 and 22–32 target the library (`bazel build //:sha256`).
Rows 17–21 target its executable consumer (`bazel build //check:check`).
Row 31 changes the theorem statement itself; row 32 changes a test client.

Compiler: Rattle built from source at upstream rev `3237c149` (x86-64 Linux).
The builds used upstream's default `checked=off` (no prechecked proof
packs trusted).

## Library (rows 1–16)

| # | Change in `src/lib.rt` | Result | Rejected by |
|---|---|---|---|
| 1 | `K[0]`: `0x428a_2f98` → `0x428a_2f99` | build fails | `k_matches = refl` (`specs/Lib.antt:74`) |
| 2 | `IV[0]`: `0x6a09_e667` → `0x6a09_e666` | build fails | `iv_matches = refl` (`specs/Lib.antt:70`) |
| 3 | `rotr`: `x << (32u32 - n)` → `x << (31u32 - n)` | build fails | `rotr`, goal `returns`: `result ≡ specs.rotr32 x n` |
| 4 | `rotr` precondition: `n < 32` → `n < 33` | build fails | `rotr`, goal `overflow_shr-result`: `args.n < 32` (counterexample `n = 32`, `x = 0`) |
| 5 | `read_word`: offset `4 * i` → `4 * i + 1` | build fails | `read_word`, goal `copy_chunk_at-bytes-requires`: `start + N ≤ length slice.now` |
| 6 | `schedule_word`: `ws[i - 15]` → `ws[i - 14]` | build fails | `schedule_word`, goal `returns` (the FIPS schedule recurrence) |
| 7 | `second_sum`: majority `(a & b) ^ (a & c) ^ (b & c)` → `(a & b) ^ (a & c) \| (b & c)` | build fails | `second_sum`, goal `returns`: `result ≡ temp2 a b c` |
| 8 | `feed_forward`: `h.wrapping_add(hh)` → `h.wrapping_add(gg)` | build fails | the explicit `feed_forward-returns` proof (`proofs/Lib.antt:138`): expected `element-v-8`, found `element-v-7` |
| 9 | `work`: round input `K[i] + W[i]` → `K[i] + W[i] + 1` | build fails | `work`, goal `loop-i-preserved` (the 64-round invariant) |
| 10 | `pad_tail`: marker byte `0x80` → `0x81` | build fails | `pad_tail`, goal `returns`: `out.new ≡ tail.now ++ specs.suffix n` |
| 11 | `pad_tail`: zero count `(119 - n % 64) % 64` → `(120 - n % 64) % 64` | build fails | `pad_tail`, goal `copy_from_slice-3-allowed` (the length field no longer fits its slot) |
| 12 | `pad_tail`: bit length `8 * n` → `8 * n + 1` | build fails | `pad_tail`, goal `returns` |
| 13 | `padded_len`: one-block threshold `n % 64 < 56` → `< 57` | build fails | `padded_len`, goal `returns-then-n-lt57-clause-size` |
| 14 | `encode`: swap the byte groups of words 6 and 7 | build fails | `encode`, goal `returns`: `result ≡ specs.encode state.now` |
| 15 | `absorb_blocks`: loop guard `rest.len() >= 64` → `> 64` | build fails | `absorb_blocks`, goal `returns`: `result ≡ specs.blocks initial input.now` |
| 16 | `digest`: tail offset `n / 64 * 64` → `n / 64 * 64 + 1` | build fails | `digest`, goals `split_at-tail-requires`, `finish_blocks-finished-requires-clause-remainder` and `returns` |

## Compiler messages

Row 1:

```
error: computed as far as they go, the two types differ only where one has `1116352408` (expected) and the other has `1116352409` (found): expected type `K ≡ k`, but this has type `K ≡ K`
  --> specs/Lib.antt:74:13
   |
74 | k_matches = refl
   |             ^^^^
```

Row 2:

```
error: computed as far as they go, the two types differ only where one has `1779033703` (expected) and the other has `1779033702` (found): expected type `IV ≡ iv`, but this has type `IV ≡ IV`
  --> specs/Lib.antt:70:14
```

Row 3:

```
error: `rotr` has goals that its tactic doesn't prove
  --> src/lib.rt:39:1
    goal returns, line 43 : ⟦result ≡ specs.rotr32 x n⟧ where x = args.x, n = args.n, result = bit_or (args.x / (2 ^ args.n)) ((args.x * (2 ^ (31 - args.n))) % (2 ^ 32))
```

Row 4:

```
error: `rotr` has goals that its tactic doesn't prove
    goal overflow_shr-result, line 43 : args.n < 32
      -- The hypotheses hold, and the goal fails, where it asks for `Prim.Native.Nat.◌<◌ known.args.n 32`, at `known.args.n` = `32`, `known.args.x` = `0`
```

Row 5:

```
error: `read_word` has goals that its tactic doesn't prove
  --> src/lib.rt:49:1
    goal copy_chunk_at-bytes-requires, line 53 : ⟦start + N ≤ length slice.now⟧ where slice = as_slice.result, start = (4 * args.i) + 1
```

## Interpreting the first nine changes

For rows 1–9, only `src/lib.rt` changed. The mathematical specification
and proof files were unchanged.

The two constant mutations fail by computation of the corresponding
list equality. The rotation and parsing mutations leave proof obligations
that the checker cannot discharge.

For the weakened rotation precondition, the checker reports a concrete
counterexample with `x = 0` and `n = 32`.

The incorrect word offset also has a direct boundary witness. For
`i = 15`, it requests four bytes starting at offset 61 of a 64-byte
array. The build reports both the failed bounds obligation and the
failed return-value obligation.

For rows 1–9 the changed builds exited with status 1. Restoring the
original implementation produced a successful build with status 0.

These experiments check that the stated contracts detect these specific
changes. They provide no independent proof that the specification
correctly transcribes FIPS 180-4.

## `check/` consumer executable (session 5)

| # | Mutation (in `check/src/main.rt`) | Rejected by |
|---|---|---|
| 17 | hex digit `87u8 + n` → `88u8 + n` | `digit` return goal (`result ≡ specs.digit n`) |
| 18 | final line feed `out.push(10)` → `out.push(13)` | `hex_line-returns` proof (check/proofs/Lib.antt) |
| 19 | `main`'s contract: success status 0 → 1 | `main-returns` proof: the write path really returns 0 |
| 20 | nibble order swapped (low nibble printed first) | `hex_line-loop-byte-preserved` loop-invariant proof |
| 21 | length guard `>=` 2^61 → `>` 2^61 | `answer`: the call to `digest` no longer meets its `length < 2^61` requirement |

All five mutated builds exited with status 1; the restored build exited 0.

## Streaming API and theorem (session 5)

| # | Mutation | Rejected by |
|---|---|---|
| 22 | `pack`: split the live buffer at `a.len() + 1` | `pack`, goal `split_at_mut-first-requires` |
| 23 | `updated`: room `65 - live.len()` | `updated`, goal `returns-then-len-room` (`result ≡ specs.advance …`) |
| 24 | `updated`: room `63 - live.len()` | `updated`, goal `full_block-block-requires` (block is 64 bytes) |
| 25 | `updated`: count `n + chunk.len() + 1` | `updated`, struct invariant (`Sha256-invariant`) on the result |
| 26 | `updated`: short branch when `chunk.len() <= room` (exact block boundary) | `updated`, goal `returns-then-len-room` |
| 27 | `updated`: `pack(chunk, live)` (order swapped) | `updated`, goal `returns-then-len-room` |
| 28 | `updated`: absorb remaining blocks from the old chaining state | `updated`, goal `returns` (full-block branch) |
| 29 | `finalize`: pass `self.count + 1` | `finalize`, `finish_blocks` requirement `n < 2^61` (rejected by the length bound, not by the value equation) |
| 30 | `new`: initial state all zeros instead of IV | `impl-Sha256-new`, goal `returns` (`result ≡ specs.absorbed []`) |
| 31 | theorem statement only: `sha256 (flatten chunks ++ [0])` | `lemmas/Streaming.antt:177`, the proof no longer type-checks |
| 32 | test client `split_digest` drops `h.update(second)` | `proofs/ForTests.antt:14`, its `result ≡ specs.sha256 input.now` |

All eleven mutated builds exited with status 1; the restored build exited 0.

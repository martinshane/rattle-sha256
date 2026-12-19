# rattle-sha256

A formally verified SHA-256 library for [Rattle](https://github.com/anthropics/rattle),
with a mathematical specification and functional correctness proofs in AnTT.

The scalar implementation accepts a complete message or a sequence of
chunks. Both APIs compute the same digest for supported inputs.

> **Status — v0.1.** One-shot SHA-256 is proven:
> `digest(input)` returns exactly the FIPS 180-4 SHA-256 digest of
> `input` (as defined in `specs/Lib.antt`) for every byte string shorter
> than 2^61 bytes, including padding and big-endian serialization.
> The streaming API (`Sha256::new`/`update`/`finalize`) is proven too, and
> an exported theorem says streaming equals one-shot for ANY split of the
> input into chunks. Checked with Rattle built from upstream rev `3237c149`.
>
> "Proven" for the library means its theorem checks: Rattle's contracts
> hold for the compiled intermediate representation (MIR). The `check/`
> consumer goes further: it is a proved executable with an unconditional
> whole-program verdict (no axioms, no foreign code). On success, it writes
> the lowercase hex of `specs.sha256` of the bytes it read, plus a line feed.
> See [check/TRUST.md](check/TRUST.md) for the I/O and length conditions.

## How this was built

Shane Martin chose to use AI to build and verify libraries for Rattle.
Claude and Codex contributed code, proofs and tests.

**What if a caller forgets the second chunk?** The [test client](src/lib.rt#L676-L688)
splits a message in two and promises to return the digest of the whole
message. In [mutation 32](MUTATIONS.md#streaming-api-and-theorem-session-5),
we deliberately omitted `h.update(second)`. The library was unchanged,
but the [proof of the caller's promise](proofs/ForTests.antt#L12-L14)
no longer checked. Restoring the call brought the build back to green.

This is evidence about functional correctness against the specification,
not a security assessment or official FIPS validation.

## Verification results

| Component | Status |
|---|---|
| Mathematical specification | Checked, including the streaming model used by the API contracts |
| Initial hash and round constants | Proven equal to the specification's tables (`iv_matches`, `k_matches`) |
| 32-bit rotation | Proven (`rotr`) |
| Big-endian word parsing | Proven (`read_word`) |
| Message schedule (64 words) | Proven (`message_schedule`, `schedule_word`, `next_word`) |
| Compression rounds and feed-forward | Proven (`round_step`, `work`, `feed_forward`) |
| Compression function | Proven (`compress`, public) |
| Tests | 22 of 22 pass: NIST's worked examples for `compress` (incl. the two-block intermediate state), padding boundaries, and one-shot digests of the empty string, `abc`, the 448-bit and 896-bit NIST messages and one million `a`s; streaming at every split point of `abc`, the 448- and 896-bit messages and block boundaries, and one million `a`s in 1,000-byte chunks |
| Mutation tests | 32 deliberate changes, each rejected by the build; see [MUTATIONS.md](MUTATIONS.md) |
| Padding (§5.1.1) | Proven (`padded_len`, `pad_tail`) |
| Digest serialization | Proven (`encode`) |
| Complete-message block processing | Proven (`absorb_blocks`, `finish_blocks`), plus the concatenation lemma `blocks_extend` |
| One-shot hashing | Proven (`digest`, public): `result ≡ specs.sha256 input.now` |
| Consumer executable (`check/`) | Proven, whole-program verdict with no axioms or foreign code: stdout = hex of `specs.sha256 stdin` + LF (exit 0), exit 2 for input of 2^61 bytes or more, exit 1 on an I/O error. Runtime output matches Python's `hashlib` on 11 inputs (`check/verify.py`) |
| Streaming hashing | Proven (`Sha256::new` ≡ `absorbed []`, `update` ≡ `advance`, `finalize` ≡ `finish`; total length < 2^61 enforced by a requirement on `update`) |
| Streaming equivalence theorem | Proven and exported: `streaming : finish (foldl advance (absorbed []) chunks) ≡ sha256 (flatten chunks)` for every chunk list, importable as `Rattle.sha256.specs.Lemmas.Streaming` |

## Specification

[`specs/Lib.antt`](specs/Lib.antt) defines byte-oriented SHA-256 following
[NIST FIPS 180-4](https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.180-4.pdf).

| FIPS section | Definition |
|---|---|
| §4.1.2 — SHA-256 functions | Imported from Rattle's SHA-256 semantics |
| §4.2.2 — Round constants | `k` |
| §5.1.1 — Padding | `zeros`, `suffix`, `pad` |
| §5.2.1 — Message parsing | `read_word` |
| §5.3.3 — Initial hash | `iv` |
| §6.2.2 — Message schedule | `message_schedule` |
| §6.2.2 — Compression | `steps`, `compress` |
| §6.2.2 — Final digest | `encode`, `sha256` |

The specification imports the word operations and round definitions from
[RattleDenotation.Sha256](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/logic/semantics/denotation/src/Sha256.antt).

The reference specification and implementation contain independent copies
of the initial hash and round constants. Two AnTT declarations check that
the corresponding tables are equal.

The supported message domain consists of byte strings shorter than
2^61 bytes, so their bit lengths fit in the 64-bit SHA-256 length field.
Messages requiring a fractional final byte are outside the scope of this
library.

## API

```rust
pub fn compress(state: &mut [u32; 8], block: &[u8; 64])
pub fn digest(input: &[u8]) -> [u8; 32]

impl Sha256 {
    pub fn new() -> Sha256
    pub fn update(&mut self, chunk: &[u8])
    pub fn finalize(self) -> [u8; 32]
}
```

The one-shot contract, which the build checks, is:

```rust
#[total]
pub fn digest(input: &[u8]) -> [u8; 32]
    requires { length input.now < 2 ^ 61 }
    ensures { result ≡ specs.sha256 input.now }
```

The [streaming theorem](lemmas/Streaming.antt#L171-L178) covers every finite
list of chunks, including empty chunks. The API has a separate length
requirement: callers must prove that the input to `digest` and the total
length after each `update` stay below 2^61 bytes. Rattle's `requires`
clauses do not perform runtime checks.

The streaming model retains a byte count, eight chaining words and the
unprocessed suffix of the message. Empty chunks are permitted.

## Building

The target is x86-64 Linux.

This project follows the external Bazel module layout demonstrated by
[Rattle's outside example](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/tests/outside).

Use sibling checkouts:

```text
workspace/
├── rattle/
│   ├── antt/
│   ├── rattle/
│   │   └── build/rattle
│   └── x86-model/
└── rattle-sha256/
```

The upstream revision for this project is:

```text
3237c1496bb7566637d2bacf51c67d8c984d4e56
```

From the parent workspace, prepare the upstream checkout:

```sh
git clone https://github.com/anthropics/rattle.git
git -C rattle checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
```

Follow the upstream
[compiler bootstrap instructions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/README.md#building-from-source).

Preserve the upstream repository's symlinks. The compiler must be available
at `../rattle/rattle/build/rattle` relative to this project.

The Bazel override selects the local checkout. It does not enforce the
upstream Git revision.

From the root of `rattle-sha256`, check the revision and run:

```sh
git -C ../rattle rev-parse HEAD
bazel build //:sha256
bazel test //:vectors
```

For incremental proof development:

```sh
bazel run //:sha256.dev
bazel run //:sha256.dev -- --only rotr
bazel run //:sha256.dev -- --only read_word
bazel run //:sha256.tests.dev
```

The `.dev` targets provide incremental feedback. A successful normal
build is required to check the complete crate.

All of these commands were run for this project with a compiler built
from upstream rev `3237c149`, with the sibling layout above.

## Verification scope and trusted base

The library theorems establish functional correctness with respect to
the mathematical specification in this repository.

The correspondence between that specification and FIPS 180-4 requires
human review. Known-answer tests provide additional independent evidence.

Rattle proves contracts about its intermediate representation, MIR.
Its verified backend provides guarantees for qualifying whole-program
builds under the upstream threat model. A library build alone does not
establish an executable-level guarantee.

The trusted base includes:

- The specification and the interpretation of its contracts.
- AnTT's kernel, elaborator, cache and compiler interface.
- Rattle's front end, MIR semantics and theorem statements.
- The compiler bootstrap, compiler executable and driver.
- The standard library contracts.
- The build system, build rules and caches.
- The x86-64 and Linux machine models and their environmental assumptions.

The upstream build machinery already assumes SHA-256 collision resistance
for parts of its cache and source identification.

Verified programs can still abort because of resource exhaustion,
including stack overflow.

See Rattle's [threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
and [detailed assumptions](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL_DETAILS.md).

## Security

This is an experimental research project built on a research-preview
toolchain.

The project makes no claims about collision resistance, preimage
resistance, constant-time execution, side-channel protection or
official FIPS validation.

Do not rely on this implementation for production security.

## License

[Apache License 2.0](LICENSE).

This is an independent project. It is not affiliated with or endorsed
by Anthropic.

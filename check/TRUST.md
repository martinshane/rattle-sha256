# Trust record for the SHA-256 consumer

## Status

Verdict observed on 2026-12-19 (UTC) on a native x86-64 Linux host
(RunPod cpu5c, AMD EPYC 9575F), Rattle revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56` built from source,
target `//check:check`, `--define checked=off`.

| Assumption category | Declared by this target | Observed verdict |
|---|---|---|
| Additional logic axioms | None | None reported; no `check.verdict.axioms` file |
| Foreign function contracts | None | None (no `cc_deps`/`rust_deps`) |
| Foreign linking | Disabled | Disabled |
| Native executable verification | Requested | Passed: Bazel exit 0, no "this verdict is conditional" message |

Executable `bazel-bin/check/check`: SHA-256
`d0e6133e810fa0e71ce0e7d116c81e4f26f04001aa85837b9eb06e7e1e74964d`
(identical to `check.verdict`, checked with `cmp`). Its output matched
Python's `hashlib.sha256` for the empty string, `abc`, bytes 0..255,
one million `a`s, and lengths 55, 56, 63, 64, 65, 119 and 120.

The build uses the proved SHA-256 library, Rattle's standard library,
and the generic input/output library from `examples/zlib/cli`.

## Intended guarantee

The executable reads bytes from standard input.

When its input is shorter than 2^61 bytes and all its input and output
calls succeed, a normal exit has status 0. The bytes written to standard
output are the lowercase hexadecimal representation of the SHA-256
digest defined in the library's mathematical specification, followed
by one ASCII line feed.

A normal exit after a failed input or output call has status 1.
An oversized input with successful I/O gives status 2 and no output.

The intermediate I/O contract permits only reads from descriptor 0
and writes to descriptor 1. Output is empty or a prefix of the correct
response after the last read returned zero.

The contract concerns the modeled system calls. It makes no guarantee
about subsequent delivery or storage of the output.

`proofs/Guarantee.antt` checks the generated guarantee of `main`.
The specification of the response is in `specs/Lib.antt`.

## Recording the verdict

Run from the repository root on the native x86-64 Linux build host.

    python3 check/verify.py > check-verdict.log 2>&1

Check the command's exit status and review the entire log.

Record the repository and Rattle revisions, local changes, Bazel exit
status, executable SHA-256, runtime comparisons, and every assumption
or unusual option reported by the compiler.

Keep the reviewed log with the corresponding build evidence.

A successful proved build may print no special success message.
A previous executable or axiom file can survive a failed build.

A verdict that prints `this verdict is conditional` needs further
review. Record every listed axiom, even if a particular proof does
not use it.

When present, the axiom report is normally at
`bazel-bin/check/check.verdict.axioms`.

A verdict involving foreign code establishes the MIR contract alone.
Such a build does not support the native executable claim above.

## Trusted base

The correctness claim assumes the accuracy of the SHA-256, hexadecimal
and I/O specifications and the contracts they import.

It also relies on the following parts of Rattle and its environment.

- AnTT's kernel, elaborator, caches and interface.
- The source and contract front end that produces MIR.
- The MIR semantics, program logic and backend refinement statements.
- The standard library contracts.
- The x86 and Linux models and their correspondence with the host.
- The proof driver and executable writer.
- The compiler executable, its bootstrap and linked libraries.
- Bazel, build rules, inputs, caches and SHA-256 collision resistance.

`checked=off` disables the use of prechecked release proof results.
Ordinary build caching remains in effect.

The machine assumptions include the modeled x86-64-v3 processor,
Linux 6.18 behavior, open standard descriptors, sufficient resources
to start, and the other conditions in Rattle's threat model.

## Limits

The program buffers its input. Memory exhaustion can occur before
it reaches the length check.

I/O may block indefinitely. Resource exhaustion, including stack
exhaustion, can abort execution. The proof does not establish that
every execution reaches a normal exit.

The project makes no claim of cryptographic security, side-channel
resistance, resource bounds or FIPS validation.

## Upstream references

- [Threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md)
- [Detailed assumptions and known issues](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL_DETAILS.md)
- [Build and contract reference](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/REFERENCE.md)

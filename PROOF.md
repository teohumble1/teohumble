# Bitcoin timestamp proofs (OpenTimestamps)

<img src="bitcoin-proof.svg" width="100%" alt="Evidence anchored on Bitcoin">

Honeypot evidence manifests from the TeoStrike honeypot, hashed with SHA-256 and timestamped on the
Bitcoin blockchain via [OpenTimestamps](https://opentimestamps.org).

Only the **hashes** are public. The manifests themselves contain attacker IPs and internal data, so
they are kept private. The `.ots` proofs show that a document with each hash below existed
no later than the listed Bitcoin block.

| Manifest | SHA-256 of manifest | Bitcoin block(s) |
|---|---|---|
| `20261010T123210Z.manifest` | `1e285f3d875dc0efa060d55037b4c2bb2cfe74ab62c62ac0cf2d9a638ffa79bf` | 970766, 970769 |
| `20261010T124322Z.manifest` | `26f3c9b18bddb995aecb990ca9356bc16b9aea1c4b7c42b2300c277ef6978686` | 970769 |
| `20261010T131415Z.manifest` | `5ceae4760950f542620c9ecb59c9ec2fca05ac2cc19a9c531b116c589358f452` | 970771, 970772 |

Block times (header): 970766 = 2026-10-10 12:37:02 UTC · 970769 = 13:10:41 UTC ·
970771 = 13:20:31 UTC · 970772 = 13:29:30 UTC.

## Expected merkle roots

Each proof commits to the merkle root of its block. The values below use the display order that
block explorers show (for example mempool.space "Merkle root"):

| Block | Merkle root |
|---|---|
| [970766](https://mempool.space/block/000000000000000000002214b528760fb88c0fdf08558cdc7d9970d1404c37d1) | `719bf2d5e06156309d517843cbf74e26e4eac5ebbe550baf6d6de547ac0f3b98` |
| [970769](https://mempool.space/block/0000000000000000000189e85080bb3bf7ec54b568cdb877c1a134aac243d8d3) | `1ae387e6b7852211630d1b6c8da324019276b2e03e78b5697393e14142184ac3` |
| [970771](https://mempool.space/block/000000000000000000018f79555821f756c4ebf78c40a0874ec62170acd4579e) | `c871fb663e2deac9fe79e61b5e522803c648753699f4299e0985cb7652f619be` |
| [970772](https://mempool.space/block/000000000000000000006cdc13961de49fbf65cd86d7dda1cf7dafd5b42677d3) | `d2650af4b4308b78e49d3c6b50db3a61600b1a9df2019f38ad6764e80f545e24` |

**Independently checked 2026-12-07** against two block explorers, [mempool.space](https://mempool.space) and
[blockstream.info](https://blockstream.info): block hash, merkle root and block time match for all 4 blocks.

## How to verify

- **Anyone:** `ots info <file>.ots` (official OpenTimestamps client) shows the hash and the Bitcoin
  attestations. Compare the merkle roots above with the block pages.
- **With the private manifest:** `ots verify <file>.manifest.ots`, or use the included stdlib-only
  verifier `ots-kiem.py`:

  ```
  python3 -I ots-kiem.py 20261010T123210Z.manifest.ots 20261010T123210Z.manifest
  ```

  This checks that the manifest's SHA-256 matches the proof and prints each Bitcoin block height
  with its expected merkle root (in header byte order). Pass `--header <height>=<80-byte-hex>` to
  compare against a raw block header.

## Scope

Only 3 of the 43 evidence manifests have a confirmed Bitcoin attestation. The other 40 are still
pending and are not included here.

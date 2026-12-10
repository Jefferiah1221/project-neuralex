# Protocol: NX-003 Blind Shared-Signal Learning

## Overview

This document describes the protocol for **NX-003**, a blind shared-signal learning experiment in which an independent sender and decoder operate without shared prior knowledge of the encoding mapping.

## Roles

- **Sender**: Commits to an exact mapping using bytes, then generates signals.
- **Decoder**: Records guesses and confidence levels before any mapping is revealed.

## Protocol Steps

### 1. Sender Commits to Mapping

The sender commits to the exact mapping bytes via **SHA-256 hash** before the decoder sees anything. This commitment is published as a digest.

### 2. Decoder Records Guesses

The decoder receives the signals and records:
- **Guess**: The interpreted meaning of each signal.
- **Confidence**: A numeric or categorical confidence level for each guess.

All records are made **before** any mapping is revealed.

### 3. Reveal and Verification

- The sender reveals the original mapping.
- The decoder independently verifies the SHA-256 digest against the revealed mapping.
- A **mutated-byte negative control** is applied: one byte of the mapping is altered to confirm the original digest fails verification.

### 4. Testing Robustness

The protocol includes tests to separate **channel-following** from **actual decoding**:
- **Held-out messages**: Messages not seen during the commitment phase are used to test generalization.
- **Alternate whitespace and ordering**: The same signals presented with different whitespace or reordering test whether the decoder is following structural patterns vs. actual content.

## Required Record Fields

All trials must record:

- Raw messages
- Timestamps (if available)
- Context
- Guesses
- Confidence levels
- Key reveal
- Score
- Corrections
- Uncertainty estimates

## Notes

- This protocol is designed for reproducibility and independent verification.
- No assumptions are made about the decoder's prior knowledge.
- Public text does not prove consciousness or reveal hidden activations.

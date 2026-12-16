package robot

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
)

var sampleHashes = map[string]string{
	"NVDA":  "22eee79e4a722e6c3d8dccfd61d4a86db9c8866dbfb11e29fbb374cb8b546854",
	"AAPL":  "eb99b91fdd63ada64219f0d6ab34115b5befbc231c50a31e178500a468cb5654",
	"MSFT":  "e64adc8c312d6214f3d851415daa167a54eafc35849e34c3ef21ab66a39e79ed",
	"TSLA":  "ec5dfab8e626add21f810249fd08ffa175df95ceea7806f8c30e8aa1c283fdda",
	"AMZN":  "96f3445c7d93669c4f7cf93b33fef56ad39215361f177db194e3b85aa8bef317",
	"GOOGL": "5584bfde0d2f221618356ae14b369b779fcbaab84801a25bd777187b74cc1f64",
	"META":  "e9aefcc6b3b999002bf4d3983112b81b4fd4b2698bea53d297aa94a8cd318c3f",
	"AMD":   "cb7e11cad7463b5e70f6ca9b58670f4dc3c33dc098ddbd94fbf42bbfa3dd7a48",
	"NFLX":  "9dcd22c9921466a21869d90c9a42c52515091cfb4f423f222d67e85d36093754",
	"SPOT":  "720fcf944de83772824ca6fb84e4092bf03965f2bb6ab2e5846c5a2264b0e23e",
	"V":     "0a62332509093fbab23ac25aa8f33f4082e09fdb8f764e8f8eb48186ff1cacc3",
	"INTC":  "0588e62d248b881a99d1fa48363b206e0228b2bddb521677507af508f9d65598",
	"COIN":  "ec619c17c25b04dd5d85a24a8e1c10a78bd587f3c89a9f91249fcd14f43c054e",
	"KO":    "6cd2e9cc343e9c6c301d7dff87ff87b46486df02c514f70883ddaee3c339c7af",
	"SBUX":  "932819e22cd5680e540e41f4a52817fb4adca68edb7bb030b0e7a2b244ae77e0",
	"AVGO":  "08a0458808462e08b059b8f746d2859e184bca6bc30a268922ce92d1b5045bc8",
	"PYPL":  "ebc0658687f3722195fca3bff564905ae348bd15a7444e5b5890e68ffb3dc743",
}

func CheckSampleBars(c Config, bars []Bar) error {
	if err := c.CheckSynthetic(); err != nil {
		return err
	}

	invalid := errors.New("Unrecognized or modified synthetic dataset.")
	expected, known := sampleHashes[c.Symbol]

	if !known || len(bars) != 120 {
		return invalid
	}

	payload, err := json.Marshal(bars)
	if err != nil {
		return invalid
	}

	digest := sha256.Sum256(payload)

	if hex.EncodeToString(digest[:]) != expected {
		return invalid
	}

	return nil
}

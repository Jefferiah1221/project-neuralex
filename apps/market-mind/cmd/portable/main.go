//go:build js && wasm

// The no-install HTML file uses exactly the same engine as the desktop
// worker. Only the in-process, offline modes are available in this build.
package main

import (
	"encoding/json"
	"errors"
	"syscall/js"

	"marketmind.local/desktop/internal/robot"
)

var current robot.Session

func update(raw string) error {
	var cmd robot.Command
	if json.Unmarshal([]byte(raw), &cmd) != nil {
		return errors.New("Invalid command.")
	}
	switch cmd.Action {
	case "start":
		c := cmd.Config
		if c.Remote() || c.Live() || c.Source == "btc-history" {
			return errors.New("Open the desktop app for connected inputs.")
		}
		if err := current.Start(cmd, "On device"); err != nil {
			return err
		}
	case "tick":
		if err := current.Check(cmd); err != nil {
			return err
		}
		if !current.Running() {
			return errors.New("Replay paused.")
		}
		if err := current.Batch(); err != nil {
			return err
		}
	default:
		if err := current.Control(cmd); err != nil {
			return err
		}
	}
	current.Touch()
	return nil
}
func handle(_ js.Value, args []js.Value) any {
	var err error
	if args[0].String() == "open" {
		current = robot.Session{}
		raw := args[1].String()
		if raw != "" {
			if json.Unmarshal([]byte(raw), &current) != nil || current.Verify() != nil || current.Run.Config.Live() || current.Run.Config.Remote() {
				current = robot.Session{}
				err = errors.New("Cannot verify this saved offline run. The original is unchanged.")
			} else if current.Running() {
				current.Pause("This file reopened. Resume when ready.")
				current.Touch()
			}
		}
	} else {
		err = update(args[1].String())
	}
	var data []byte
	if err != nil {
		data, _ = json.Marshal(map[string]string{"error": err.Error()})
	} else {
		data, _ = json.Marshal(map[string]any{"session": current, "features": map[string]bool{"desktop": false}})
	}
	return string(data)
}
func main() {
	js.Global().Set("paperCommand", js.FuncOf(handle))
	select {}
}
